from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'
    # Preserve the deployed swappable-user identity and migration history.
    label = 'core'
    verbose_name = 'Accounts'
