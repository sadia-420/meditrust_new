from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.http import HttpResponse
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from config.throttle import rate_limit, too_many
from config.web import error_page
from medicines.models import Batch, MedicineUnit  # noqa: F401
from tracking.models import VerificationLog  # noqa: F401
from .forms import RegisterForm, RoleAuthenticationForm
from .models import User


def home(request):
    # Real numbers only. A figure is shown once it is non-zero, so the page never displays "0".
    stats = {
        'scans': VerificationLog.objects.count(),
        'pharmacies': User.objects.filter(role=User.Role.RETAILER, is_verified=True).count(),
        'manufacturers': User.objects.filter(role=User.Role.MANUFACTURER, is_verified=True).count(),
        'strips': MedicineUnit.objects.count(),
    }
    return render(request, 'ui/landing.html', {'stats': stats})


def privacy(request):
    return render(request, 'ui/privacy.html', {'contact_email': settings.CONTACT_EMAIL})


def terms(request):
    return render(request, 'ui/terms.html', {'contact_email': settings.CONTACT_EMAIL})


def faq(request):
    return render(request, 'ui/faq.html')


def robots_txt(request):
    base = request.build_absolute_uri('/').rstrip('/')
    body = ('User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /dashboard/\nDisallow: /manufacturer/\n'
            'Disallow: /pharmacy/\nDisallow: /verify/\nDisallow: /api/\nDisallow: /login/\n'
            f'Sitemap: {base}/sitemap.xml\n')
    return HttpResponse(body, content_type='text/plain')


def sitemap_xml(request):
    base = request.build_absolute_uri('/').rstrip('/')
    pages = ['/', '/scan/', '/report/', '/faq/', '/privacy/', '/terms/']
    urls = ''.join(f'<url><loc>{base}{p}</loc></url>' for p in pages)
    return HttpResponse('<?xml version="1.0" encoding="UTF-8"?>'
                        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>',
                        content_type='application/xml')


@never_cache
@rate_limit('login')
def login_view(request, portal=None):
    roles = {'manufacturer': User.Role.MANUFACTURER, 'pharmacy': User.Role.RETAILER, 'admin': User.Role.ADMIN}
    if request.user.is_authenticated:
        return redirect('ui:dashboard')
    username_key = 'rl:login_user:' + request.POST.get('username', '').strip().lower()[:150]
    limit, window = settings.RATE_LIMITS['login_user']
    if request.method == 'POST' and cache.get(username_key, 0) >= limit:
        return too_many(request)  # this account is temporarily locked after repeated failures
    form = RoleAuthenticationForm(request, data=request.POST or None, expected_role=roles.get(portal))
    if request.method == 'POST' and not form.is_valid():
        cache.add(username_key, 0, window)
        try:
            cache.incr(username_key)
        except ValueError:
            pass
    if request.method == 'POST' and form.is_valid():
        cache.delete(username_key)
        login(request, form.get_user())
        target = request.POST.get('next', '')
        if target and url_has_allowed_host_and_scheme(target, {request.get_host()}, require_https=request.is_secure()):
            return redirect(target)
        return redirect('ui:dashboard')
    return render(request, 'ui/login.html', {'form': form, 'portal': portal,
        'portal_name': {'manufacturer': 'Manufacturer', 'pharmacy': 'Pharmacy / retailer', 'admin': 'Administrator'}.get(portal, ''),
        'next': request.POST.get('next', request.GET.get('next', ''))})


@require_POST
def logout_view(request):
    logout(request)
    return redirect('ui:landing')


@rate_limit('register')
def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        user.is_verified = False
        user.save()
        messages.success(request, 'Account created. An administrator must approve your organisation before you can manage stock.')
        return redirect('ui:login')
    return render(request, 'ui/register.html', {'form': form})


@login_required
def dashboard(request):
    if not request.user.is_verified:
        return render(request, 'ui/pending.html', status=403)
    if request.user.role == User.Role.MANUFACTURER:
        return redirect('ui:manufacturer')
    if request.user.role == User.Role.RETAILER:
        return redirect('ui:pharmacy')
    if request.user.role != User.Role.ADMIN:
        return error_page(request, 'This account has no recognised portal role.')
    from . import panel
    return render(request, 'ui/admin.html', {**panel.overview_context(), 'panel': 'overview'})
