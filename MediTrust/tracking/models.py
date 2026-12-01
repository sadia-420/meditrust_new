from django.conf import settings
from django.db import models


class OwnershipTransfer(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        CONFIRMED = 'CONFIRMED', 'Confirmed'

    unit = models.ForeignKey('medicines.MedicineUnit', on_delete=models.CASCADE, related_name='transfers')
    from_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_transfers')
    to_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_transfers')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    transfer_date = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'core_ownershiptransfer'


class VerificationLog(models.Model):
    unit = models.ForeignKey('medicines.MedicineUnit', on_delete=models.CASCADE, related_name='logs', null=True, blank=True)
    scanned_at = models.DateTimeField(auto_now_add=True)
    location = models.CharField(max_length=100, blank=True)
    scan_count = models.PositiveIntegerField(default=1)
    is_suspicious = models.BooleanField(default=False)
    visitor_fingerprint = models.CharField(max_length=64, blank=True)
    verification_result = models.CharField(max_length=32, blank=True)
    submitted_code = models.CharField(max_length=128, blank=True)

    class Meta:
        db_table = 'core_verificationlog'


class Sale(models.Model):
    unit = models.ForeignKey('medicines.MedicineUnit', on_delete=models.PROTECT, related_name='sales')
    retailer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='sales')
    quantity = models.PositiveIntegerField()
    sold_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'core_sale'
        ordering = ['-sold_at', '-id']


class SuspiciousReport(models.Model):
    """A public report that a medicine or pack looks wrong. Reviewed by an administrator."""

    class Reason(models.TextChoices):
        FAKE = 'FAKE', 'Looks fake or tampered'
        SOLD_TWICE = 'SOLD_TWICE', 'Offered for sale again'
        EXPIRED = 'EXPIRED', 'Expired but still on sale'
        QR_PROBLEM = 'QR_PROBLEM', 'QR or serial does not work'
        OTHER = 'OTHER', 'Something else'

    serial = models.CharField(max_length=40, blank=True)
    reason = models.CharField(max_length=20, choices=Reason.choices, default=Reason.OTHER)
    details = models.TextField(max_length=1500)
    where_bought = models.CharField(max_length=150, blank=True)
    contact = models.CharField(max_length=150, blank=True)
    unit = models.ForeignKey('medicines.MedicineUnit', on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed = models.BooleanField(default=False)
    ip_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_reason_display()} ({self.serial or "no serial"})'
