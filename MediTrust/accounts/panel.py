"""MediTrust admin panel: approve organisations, review public reports, watch batches and alerts."""
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from config.web import role_required
from medicines.models import Batch, MedicineUnit
from tracking.models import SuspiciousReport, VerificationLog
from .models import User

admin_only = role_required(User.Role.ADMIN)


def _log(request, obj, message):
    """Audit trail: shows in /admin/ under 'History' and 'Recent actions'."""
    LogEntry.objects.create(user_id=request.user.pk, content_type=ContentType.objects.get_for_model(obj),
                            object_id=obj.pk, object_repr=str(obj)[:200], action_flag=CHANGE, change_message=message)


def _back(name, **params):
    params = {k: v for k, v in params.items() if v}
    return redirect(reverse(name) + ('?' + urlencode(params) if params else ''))


def badges():
    return {
        'pending_orgs': User.objects.exclude(role='ADMIN').filter(is_verified=False, is_active=True).count(),
        'open_reports': SuspiciousReport.objects.filter(reviewed=False).count(),
    }


def overview_context():
    week = timezone.now() - timedelta(days=7)
    today = timezone.localdate()
    ctx = badges()
    ctx.update({
        'units_total': MedicineUnit.objects.count(),
        'scans_total': VerificationLog.objects.count(),
        'alerts_7d': VerificationLog.objects.filter(is_suspicious=True, scanned_at__gte=week).count(),
        'batches_total': Batch.objects.count(),
        'batches_active': Batch.objects.filter(is_recalled=False, expiry_date__gte=today).count(),
        'batches_recalled': Batch.objects.filter(is_recalled=True).count(),
        'orgs_total': User.objects.exclude(role='ADMIN').count(),
        'latest_pending': User.objects.exclude(role='ADMIN').filter(is_verified=False, is_active=True).order_by('-date_joined')[:5],
        'latest_reports': SuspiciousReport.objects.select_related('unit')[:5],
        'latest_alerts': VerificationLog.objects.filter(is_suspicious=True).select_related('unit')[:5],
    })
    return ctx


def _notify_approved(request, user):
    if not user.email:
        return
    base = settings.PUBLIC_BASE_URL or request.build_absolute_uri('/').rstrip('/')
    send_mail('Your MediTrust account is approved',
              f'Hello {user.get_username()},\n\nYour organisation has been approved. You can now log in:\n{base}/login/\n\nMediTrust',
              None, [user.email], fail_silently=True)


@admin_only
def organisations(request):
    tab = request.GET.get('tab') or request.POST.get('tab') or 'pending'
    q = (request.GET.get('q') or request.POST.get('q') or '').strip()[:80]
    if request.method == 'POST':
        user = get_object_or_404(User.objects.exclude(role='ADMIN'), pk=request.POST.get('user'))
        action = request.POST.get('action')
        name = user.organization_name or user.username
        if action == 'approve':
            user.is_verified, user.is_active = True, True
            user.save(update_fields=['is_verified', 'is_active'])
            _notify_approved(request, user)
            messages.success(request, f'Approved {name}. They can now log in.')
        elif action == 'revoke':
            user.is_verified = False
            user.save(update_fields=['is_verified'])
            messages.success(request, f'Removed approval from {name}. They cannot manage stock until approved again.')
        elif action in ('reject', 'deactivate'):
            user.is_active = False
            user.save(update_fields=['is_active'])
            messages.success(request, f'{name} is now blocked from logging in.')
        elif action == 'activate':
            user.is_active = True
            user.save(update_fields=['is_active'])
            messages.success(request, f'{name} can log in again.')
        else:
            messages.error(request, 'Unknown action.')
            return _back('ui:panel_organisations', tab=tab, q=q)
        _log(request, user, f'Admin panel: {action}')
        return _back('ui:panel_organisations', tab=tab, q=q)

    base = User.objects.exclude(role='ADMIN')
    tabs = {
        'pending': base.filter(is_verified=False, is_active=True),
        'approved': base.filter(is_verified=True, is_active=True),
        'blocked': base.filter(is_active=False),
        'all': base,
    }
    rows = tabs.get(tab, tabs['pending'])
    if tab not in tabs:
        tab = 'pending'
    if q:
        rows = rows.filter(Q(username__icontains=q) | Q(organization_name__icontains=q) | Q(email__icontains=q) | Q(license_no__icontains=q))
    page = Paginator(rows.order_by('-date_joined'), 15).get_page(request.GET.get('page'))
    return render(request, 'ui/panel_orgs.html', {
        'page_obj': page, 'tab': tab, 'q': q, 'counts': {k: v.count() for k, v in tabs.items()},
        'qs': ('&tab=' + tab) + (('&q=' + urlencode({'q': q})[2:]) if q else ''), 'panel': 'orgs', **badges()})


@admin_only
def reports(request):
    status = request.GET.get('status') or request.POST.get('status') or 'new'
    if request.method == 'POST':
        report = get_object_or_404(SuspiciousReport, pk=request.POST.get('report'))
        report.reviewed = request.POST.get('action') == 'review'
        report.save(update_fields=['reviewed'])
        _log(request, report, 'Admin panel: marked reviewed' if report.reviewed else 'Admin panel: reopened')
        messages.success(request, 'Report marked as reviewed.' if report.reviewed else 'Report reopened.')
        return _back('ui:panel_reports', status=status)
    rows = SuspiciousReport.objects.select_related('unit__batch__medicine')
    if status == 'new':
        rows = rows.filter(reviewed=False)
    elif status == 'reviewed':
        rows = rows.filter(reviewed=True)
    else:
        status = 'all'
    page = Paginator(rows, 10).get_page(request.GET.get('page'))
    return render(request, 'ui/panel_reports.html', {'page_obj': page, 'status': status, 'qs': '&status=' + status,
                                                    'panel': 'reports', **badges()})


@admin_only
def batches(request):
    q = (request.GET.get('q') or '').strip()[:80]
    state = request.GET.get('state', 'all')
    today = timezone.localdate()
    rows = Batch.objects.select_related('medicine__manufacturer').annotate(
        strips=Count('units'), sold=Sum('units__sold_pills')).order_by('-created_at')
    if state == 'active':
        rows = rows.filter(is_recalled=False, expiry_date__gte=today)
    elif state == 'recalled':
        rows = rows.filter(is_recalled=True)
    elif state == 'expired':
        rows = rows.filter(is_recalled=False, expiry_date__lt=today)
    else:
        state = 'all'
    if q:
        rows = rows.filter(Q(batch_number__icontains=q) | Q(medicine__name__icontains=q) | Q(medicine__manufacturer__organization_name__icontains=q))
    page = Paginator(rows, 15).get_page(request.GET.get('page'))
    return render(request, 'ui/panel_batches.html', {'page_obj': page, 'q': q, 'state': state,
        'qs': '&state=' + state + (('&' + urlencode({'q': q})) if q else ''), 'panel': 'batches', **badges()})


@admin_only
def alerts(request):
    result = request.GET.get('result', '')
    rows = VerificationLog.objects.filter(is_suspicious=True).select_related('unit').order_by('-scanned_at')
    kinds = list(VerificationLog.objects.filter(is_suspicious=True).values_list('verification_result', flat=True).distinct())
    if result in kinds:
        rows = rows.filter(verification_result=result)
    else:
        result = ''
    page = Paginator(rows, 25).get_page(request.GET.get('page'))
    return render(request, 'ui/panel_alerts.html', {'page_obj': page, 'kinds': sorted(k for k in kinds if k), 'result': result,
        'qs': ('&' + urlencode({'result': result})) if result else '', 'panel': 'alerts', **badges()})
