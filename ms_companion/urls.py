"""
URL configuration for ms_companion project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.authtoken.views import obtain_auth_token
from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    
    # API endpoints
    path("api/auth/", include("authentication.urls")),
    path("api/token/", obtain_auth_token, name="api_token_auth"),
    
    # Main application URLs
    path("", views.home, name="home"),
    path("profile/", views.profile, name="profile"),
    path("consents/", views.consents, name="consents"),
    path("logout/", views.custom_logout, name="logout"),
    
    # App-specific URLs
    path("journal/", include("journaling.urls")),
    path("ai/", include("ai_companion.urls")),
    
    # Authentication URLs (for template-based views)
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    
    # Role-specific dashboard URLs
    path("patient/", views.patient_dashboard, name="patient_dashboard"),
    path("caregiver/", views.caregiver_dashboard, name="caregiver_dashboard"),
    path("clinician/", views.clinician_dashboard, name="clinician_dashboard"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
]

# Serve media and static files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
