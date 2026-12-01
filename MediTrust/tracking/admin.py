from django.contrib import admin
from config.admin_utils import ReadOnlyAdmin
from .models import OwnershipTransfer, Sale, VerificationLog


@admin.register(VerificationLog)
class LogAdmin(ReadOnlyAdmin):
    list_display = ('scanned_at', 'unit', 'verification_result', 'is_suspicious', 'location')
    list_filter = ('verification_result', 'is_suspicious')


admin.site.register(OwnershipTransfer, ReadOnlyAdmin)
admin.site.register(Sale, ReadOnlyAdmin)


from .models import SuspiciousReport


@admin.register(SuspiciousReport)
class SuspiciousReportAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'reason', 'serial', 'reviewed')
    list_filter = ('reason', 'reviewed')
    search_fields = ('serial', 'details', 'where_bought')
    readonly_fields = ('created_at', 'ip_hash', 'unit')
