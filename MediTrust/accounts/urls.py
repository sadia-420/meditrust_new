from django.conf import settings
from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy
from config.throttle import rate_limit
from . import panel, views

urlpatterns = [
    path('', views.home, name='landing'),
    path('login/', views.login_view, name='login'),
    path('login/manufacturer/', views.login_view, {'portal': 'manufacturer'}, name='manufacturer_login'),
    path('login/pharmacy/', views.login_view, {'portal': 'pharmacy'}, name='retailer_login'),
    path('login/admin/', views.login_view, {'portal': 'admin'}, name='admin_login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    # Forgot password (email link)
    path('password-reset/', rate_limit('reset')(auth_views.PasswordResetView.as_view(
        template_name='ui/password_reset_form.html',
        email_template_name='ui/password_reset_email.txt',
        subject_template_name='ui/password_reset_subject.txt',
        success_url=reverse_lazy('ui:password_reset_done'),
        extra_email_context={'base_url': settings.PUBLIC_BASE_URL})), name='password_reset'),
    path('password-reset/sent/', auth_views.PasswordResetDoneView.as_view(
        template_name='ui/password_reset_done.html'), name='password_reset_done'),
    path('password-reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='ui/password_reset_confirm.html',
        success_url=reverse_lazy('ui:password_reset_complete')), name='password_reset_confirm'),
    path('password-reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='ui/password_reset_complete.html'), name='password_reset_complete'),
    # Admin panel
    path('panel/organisations/', panel.organisations, name='panel_organisations'),
    path('panel/reports/', panel.reports, name='panel_reports'),
    path('panel/batches/', panel.batches, name='panel_batches'),
    path('panel/alerts/', panel.alerts, name='panel_alerts'),
    path('privacy/', views.privacy, name='privacy'),
    path('terms/', views.terms, name='terms'),
    path('faq/', views.faq, name='faq'),
    path('robots.txt', views.robots_txt, name='robots'),
    path('sitemap.xml', views.sitemap_xml, name='sitemap'),
]
