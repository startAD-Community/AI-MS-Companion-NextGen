"""
Community Forum Django app configuration.
"""

from django.apps import AppConfig


class CommunityConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'community'
    verbose_name = 'Community Forum'
    
    def ready(self):
        """
        Import signals when the app is ready.
        """
        import community.signals