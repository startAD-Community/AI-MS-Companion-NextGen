"""
Authentication URL Configuration

URL patterns for authentication and user management.
"""

from django.urls import path
from . import views
from . import privacy_views

urlpatterns = [
    # Authentication endpoints
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    
    # User and profile endpoints
    path('user/', views.user_info, name='user_info'),
    path('profile/', views.profile, name='profile'),
    path('consents/', views.consents, name='consents'),
    
    # Privacy settings
    path('privacy/', privacy_views.privacy_settings, name='privacy_settings'),
    path('privacy/preview/', privacy_views.privacy_preview, name='privacy_preview'),
    path('privacy/update-level/', privacy_views.update_privacy_level, name='update_privacy_level'),
    path('privacy/toggle-sharing/', privacy_views.toggle_data_sharing, name='toggle_data_sharing'),
]


