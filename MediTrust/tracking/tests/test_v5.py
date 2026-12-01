import re
from datetime import timedelta

from django.contrib.admin.models import LogEntry
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from medicines.forms import MedicineForm
from medicines.models import Batch, Medicine, MedicineUnit
from medicines.utils import generate_hash, generate_serial
from tracking.models import SuspiciousReport, VerificationLog


def make_unit(maker, owner, **medicine_extra):
    med = Medicine.objects.create(name='Napa', generic_name='Paracetamol', manufacturer=maker,
                                  description='Relief of fever and mild pain.',
                                  dosage_info='1 tablet every 6 hours.',
                                  side_effects='Rare rash.', precautions='Not for liver disease.',
                                  composition='Paracetamol 500 mg', **medicine_extra)
    batch = Batch.objects.create(medicine=med, batch_number='B-1', manufacture_date=timezone.localdate(),
                                 expiry_date=timezone.localdate() + timedelta(days=200))
    return MedicineUnit.objects.create(batch=batch, current_owner=owner, unique_hash_code=generate_hash(),
                                       serial_number=generate_serial())


class PasswordResetTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user('pharma', password='OldPassword-123', email='shop@example.com', role='RETAILER')

    def test_login_page_links_to_reset(self):
        self.assertContains(self.client.get('/login/'), 'Forgot your password?')

    def test_full_reset_flow_by_email(self):
        response = self.client.post('/password-reset/', {'email': 'SHOP@example.com'})
        self.assertRedirects(response, '/password-reset/sent/')
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['shop@example.com'])
        link = re.search(r'(/password-reset/[^\s/]+/[^\s/]+/)', mail.outbox[0].body).group(1)
        page = self.client.get(link, follow=True)
        self.assertContains(page, 'Choose a new password')
        done = self.client.post(page.redirect_chain[-1][0], {'new_password1': 'BrandNew-Pass-9876', 'new_password2': 'BrandNew-Pass-9876'})
        self.assertRedirects(done, '/password-reset/done/')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('BrandNew-Pass-9876'))
        # the link cannot be used twice
        self.assertContains(Client().get(link, follow=True), 'no longer works')

    def test_unknown_email_gives_same_answer_and_sends_nothing(self):
        response = self.client.post('/password-reset/', {'email': 'nobody@example.com'})
        self.assertRedirects(response, '/password-reset/sent/')
        self.assertEqual(len(mail.outbox), 0)

    def test_blocked_account_gets_no_email(self):
        self.user.is_active = False
        self.user.save()
        self.client.post('/password-reset/', {'email': 'shop@example.com'})
        self.assertEqual(len(mail.outbox), 0)

    def test_reset_requests_are_rate_limited(self):
        for _ in range(5):
            self.client.post('/password-reset/', {'email': 'x@example.com'})
        self.assertEqual(self.client.post('/password-reset/', {'email': 'x@example.com'}).status_code, 429)

    def test_duplicate_email_cannot_register(self):
        response = self.client.post('/register/', {
            'role': 'RETAILER', 'organization_name': 'Dup', 'license_no': 'X1', 'address': 'Dhaka',
            'email': 'Shop@Example.com', 'username': 'dup', 'password1': 'LongPassword-4455', 'password2': 'LongPassword-4455'})
        self.assertContains(response, 'already exists')
        self.assertFalse(User.objects.filter(username='dup').exists())


class MedicineInfoTests(TestCase):
    def setUp(self):
        cache.clear()
        self.maker = User.objects.create_user('maker', password='TestPassword1!', role='MANUFACTURER', is_verified=True)
        self.shop = User.objects.create_user('shop', password='TestPassword1!', role='RETAILER', is_verified=True)
        self.unit = make_unit(self.maker, self.shop)

    def get(self, unit=None):
        unit = unit or self.unit
        return self.client.get(reverse('ui:verify', args=[unit.unique_hash_code]) + '?sig=' + unit.integrity_signature)

    def test_verified_pack_shows_uses_dosage_and_side_effects(self):
        response = self.get()
        self.assertContains(response, 'About this medicine')
        self.assertContains(response, 'What it is used for')
        self.assertContains(response, 'Relief of fever and mild pain.')
        self.assertContains(response, '1 tablet every 6 hours.')
        self.assertContains(response, 'Rare rash.')
        self.assertContains(response, 'Not for liver disease.')

    def test_information_hidden_for_recalled_batch(self):
        self.unit.batch.is_recalled = True
        self.unit.batch.save()
        response = self.get()
        self.assertContains(response, 'information is hidden')
        self.assertNotContains(response, '1 tablet every 6 hours.')

    def test_information_hidden_for_expired_batch(self):
        Batch.objects.filter(pk=self.unit.batch.pk).update(expiry_date=timezone.localdate() - timedelta(days=1))
        self.assertNotContains(self.get(), '1 tablet every 6 hours.')

    def test_information_hidden_when_details_were_tampered(self):
        Medicine.objects.filter(pk=self.unit.batch.medicine.pk).update(dosage_info='Take 20 tablets.')
        response = self.get()
        self.assertNotContains(response, 'Take 20 tablets.')

    def test_new_medicine_requires_uses_dosage_and_side_effects(self):
        form = MedicineForm({'name': 'X', 'generic_name': 'y'})
        self.assertFalse(form.is_valid())
        for field in ('description', 'dosage_info', 'side_effects'):
            self.assertIn(field, form.errors)
        ok = MedicineForm({'name': 'X', 'generic_name': 'y', 'description': 'u', 'dosage_info': 'd', 'side_effects': 's'})
        self.assertTrue(ok.is_valid(), ok.errors)

    def test_manufacturer_page_labels_are_patient_friendly(self):
        client = Client()
        client.force_login(self.maker)
        page = client.get('/manufacturer/medicine/new/')
        self.assertContains(page, 'Uses (what is it for?)')
        self.assertContains(page, 'cannot be edited after you create a batch')


class AdminPanelTests(TestCase):
    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_superuser('boss', password='TestPassword1!', email='boss@example.com')
        self.pending = User.objects.create_user('newshop', password='TestPassword1!', role='RETAILER', email='new@example.com',
                                                organization_name='New Shop', license_no='L-1', is_verified=False)
        self.client = Client()
        self.client.force_login(self.admin)

    def test_only_admin_can_open_panel_pages(self):
        shop = User.objects.create_user('s', password='TestPassword1!', role='RETAILER', is_verified=True)
        other = Client()
        other.force_login(shop)
        for name in ('panel_organisations', 'panel_reports', 'panel_batches', 'panel_alerts'):
            self.assertNotEqual(other.get(reverse('ui:' + name)).status_code, 200, name)
            self.assertEqual(Client().get(reverse('ui:' + name)).status_code, 302, name)

    def test_all_panel_pages_render(self):
        for name in ('dashboard', 'panel_organisations', 'panel_reports', 'panel_batches', 'panel_alerts'):
            self.assertEqual(self.client.get(reverse('ui:' + name)).status_code, 200, name)

    def test_overview_counts_waiting_organisations(self):
        page = self.client.get('/dashboard/')
        self.assertContains(page, 'Waiting for approval')
        self.assertContains(page, 'New Shop')

    def test_approve_organisation_sends_email_and_is_logged(self):
        response = self.client.post('/panel/organisations/', {'user': self.pending.pk, 'action': 'approve', 'tab': 'pending'})
        self.assertEqual(response.status_code, 302)
        self.pending.refresh_from_db()
        self.assertTrue(self.pending.is_verified)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('approved', mail.outbox[0].subject)
        self.assertTrue(LogEntry.objects.filter(object_id=str(self.pending.pk), user=self.admin).exists())

    def test_reject_block_and_unblock(self):
        self.client.post('/panel/organisations/', {'user': self.pending.pk, 'action': 'reject'})
        self.pending.refresh_from_db()
        self.assertFalse(self.pending.is_active)
        self.assertContains(self.client.get('/panel/organisations/?tab=blocked'), 'New Shop')
        self.client.post('/panel/organisations/', {'user': self.pending.pk, 'action': 'activate'})
        self.pending.refresh_from_db()
        self.assertTrue(self.pending.is_active)

    def test_revoke_approval(self):
        self.pending.is_verified = True
        self.pending.save()
        self.client.post('/panel/organisations/', {'user': self.pending.pk, 'action': 'revoke'})
        self.pending.refresh_from_db()
        self.assertFalse(self.pending.is_verified)

    def test_admin_accounts_cannot_be_changed_from_the_panel(self):
        response = self.client.post('/panel/organisations/', {'user': self.admin.pk, 'action': 'deactivate'})
        self.assertEqual(response.status_code, 404)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_search_and_tabs(self):
        self.assertContains(self.client.get('/panel/organisations/?tab=all&q=New+Shop'), 'New Shop')
        self.assertNotContains(self.client.get('/panel/organisations/?tab=all&q=zzzz'), 'New Shop')

    def test_review_and_reopen_report(self):
        report = SuspiciousReport.objects.create(reason='FAKE', serial='MT-1', details='Printing looked blurry on the box.')
        self.assertContains(self.client.get('/panel/reports/'), 'Printing looked blurry')
        self.client.post('/panel/reports/', {'report': report.pk, 'action': 'review'})
        report.refresh_from_db()
        self.assertTrue(report.reviewed)
        self.assertNotContains(self.client.get('/panel/reports/?status=new'), 'Printing looked blurry')
        self.client.post('/panel/reports/', {'report': report.pk, 'action': 'reopen'})
        report.refresh_from_db()
        self.assertFalse(report.reviewed)

    def test_batches_and_alerts_lists(self):
        maker = User.objects.create_user('mk', password='TestPassword1!', role='MANUFACTURER', is_verified=True)
        unit = make_unit(maker, maker)
        VerificationLog.objects.create(unit=unit, verification_result='REUSED_CODE', is_suspicious=True, submitted_code='x')
        self.assertContains(self.client.get('/panel/batches/'), 'B-1')
        self.assertContains(self.client.get('/panel/batches/?state=recalled'), 'No batches match')
        self.assertContains(self.client.get('/panel/alerts/'), 'REUSED_CODE')
        self.assertContains(self.client.get('/panel/alerts/?result=REUSED_CODE'), unit.serial_number)

    def test_approved_organisation_can_now_log_in_to_portal(self):
        self.client.post('/panel/organisations/', {'user': self.pending.pk, 'action': 'approve'})
        other = Client()
        response = other.post('/login/pharmacy/', {'username': 'newshop', 'password': 'TestPassword1!'})
        self.assertEqual(response.status_code, 302)


class MobileLayoutTests(TestCase):
    def test_header_has_menu_button_and_scan_shortcut(self):
        html = self.client.get('/').content.decode()
        self.assertIn('class="nav-toggle"', html)
        self.assertIn('viewport-fit=cover', html)
        self.assertIn('nav-scan', html)

    def test_tables_are_marked_for_phone_cards(self):
        maker = User.objects.create_user('mk2', password='TestPassword1!', role='MANUFACTURER', is_verified=True)
        make_unit(maker, maker)
        client = Client()
        client.force_login(maker)
        self.assertContains(client.get('/manufacturer/'), 'class="stack"')
