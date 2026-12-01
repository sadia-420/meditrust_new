from datetime import timedelta
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from accounts.models import User
from medicines.models import Batch, Medicine, MedicineUnit
from medicines.utils import generate_hash, generate_serial
from tracking.models import SuspiciousReport


class PublicPageTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_home_never_shows_fake_or_zero_stats(self):
        html = self.client.get('/').content.decode()
        self.assertNotIn('data-counter="32000"', html)
        self.assertNotIn('verified accuracy', html)
        self.assertNotIn('Trusted by pharmacies nationwide', html)
        self.assertNotIn('MediTrust in numbers', html)  # empty database: strip hidden, never "0"
        self.assertIn('Example only', html)

    def test_home_shows_real_numbers_when_they_exist(self):
        User.objects.create_user('shop', password='TestPassword1!', role='RETAILER', is_verified=True)
        html = self.client.get('/').content.decode()
        self.assertIn('Approved pharmacies', html)
        self.assertIn('data-counter="1">1<', html)

    def test_legal_faq_and_seo_pages_load(self):
        for url in ['/privacy/', '/terms/', '/faq/', '/report/', '/robots.txt', '/sitemap.xml']:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertContains(self.client.get('/'), 'rel="canonical"')
        self.assertContains(self.client.get('/robots.txt'), 'Disallow: /admin/')

    def test_footer_legal_links_are_real(self):
        html = self.client.get('/').content.decode()
        self.assertIn('href="/privacy/"', html)
        self.assertIn('href="/terms/"', html)
        self.assertNotIn('href="#">Privacy', html)

    def test_security_headers(self):
        response = self.client.get('/')
        self.assertIn('camera=(self)', response['Permissions-Policy'])

    def test_bangla_switch(self):
        response = self.client.post('/i18n/setlang/', {'language': 'bn', 'next': '/'}, follow=True)
        self.assertContains(response, '\u0993\u09b7\u09c1\u09a7')  # "ওষুধ"
        self.assertContains(response, 'lang="bn"')


class ReportTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_report_saved_and_linked_to_unit(self):
        maker = User.objects.create_user('m', password='TestPassword1!', role='MANUFACTURER')
        shop = User.objects.create_user('s', password='TestPassword1!', role='RETAILER')
        med = Medicine.objects.create(name='X', generic_name='x', manufacturer=maker)
        batch = Batch.objects.create(medicine=med, batch_number='B1', expiry_date=timezone.localdate() + timedelta(days=90))
        unit = MedicineUnit.objects.create(batch=batch, current_owner=shop, unique_hash_code=generate_hash(), serial_number=generate_serial())
        response = self.client.post('/report/', {'serial': unit.serial_number.lower(), 'reason': 'FAKE',
            'details': 'The printing looks blurry and the box feels different.', 'where_bought': 'Street shop', 'contact': ''})
        self.assertRedirects(response, '/report/thanks/')
        report = SuspiciousReport.objects.get()
        self.assertEqual(report.unit, unit)
        self.assertEqual(report.serial, unit.serial_number)
        self.assertNotIn('127.0.0.1', report.ip_hash)

    def test_honeypot_and_short_text_rejected(self):
        self.client.post('/report/', {'reason': 'FAKE', 'details': 'bot text that is long enough', 'website': 'http://spam'})
        self.client.post('/report/', {'reason': 'FAKE', 'details': 'bad'})
        self.assertEqual(SuspiciousReport.objects.count(), 0)

    def test_report_rate_limited(self):
        for _ in range(5):
            self.client.post('/report/', {'reason': 'OTHER', 'details': 'Something looks wrong here today.'})
        self.assertEqual(self.client.post('/report/', {'reason': 'OTHER', 'details': 'One more report please.'}).status_code, 429)


class ThrottleTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user('pharma', password='CorrectHorse-99', role='RETAILER')

    def test_account_locks_after_repeated_failures(self):
        for _ in range(8):
            self.assertEqual(self.client.post('/login/', {'username': 'pharma', 'password': 'wrong'}).status_code, 200)
        # even the right password is refused while locked
        self.assertEqual(self.client.post('/login/', {'username': 'pharma', 'password': 'CorrectHorse-99'}).status_code, 429)

    def test_successful_login_still_works(self):
        response = self.client.post('/login/', {'username': 'pharma', 'password': 'CorrectHorse-99'})
        self.assertEqual(response.status_code, 302)

    def test_serial_lookup_rate_limited(self):
        for _ in range(60):
            self.client.post('/scan/', {'code': 'MT-AAAAAAAAAA'})
        self.assertEqual(self.client.post('/scan/', {'code': 'MT-AAAAAAAAAA'}).status_code, 429)


class AdminDashboardTests(TestCase):
    def test_admin_sees_public_reports(self):
        admin = User.objects.create_superuser('boss', password='TestPassword1!')
        SuspiciousReport.objects.create(reason='FAKE', serial='MT-1234567890', details='Packaging looked reprinted.')
        self.client.force_login(admin)
        response = self.client.get('/dashboard/')
        self.assertContains(response, 'Public reports')
        self.assertContains(response, 'Packaging looked reprinted.')
        self.assertContains(response, '1 to review')
