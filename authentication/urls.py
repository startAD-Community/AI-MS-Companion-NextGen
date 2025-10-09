"""
Authentication URL Configuration

URL patterns for authentication and user management.
"""

from django.urls import path
from . import views

urlpatterns = [
    # Authentication endpoints
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    
    # User and profile endpoints
    path('user/', views.user_info, name='user_info'),
    path('profile/', views.profile, name='profile'),
    path('consents/', views.consents, name='consents'),
]


