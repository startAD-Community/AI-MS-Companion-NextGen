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
    
    # Health check endpoint
    path("health/", views.health_check, name="health_check"),
    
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
    path("api/chat/", include("chat.urls")),
    path("chat/", include("chat.template_urls")),
    path("forum/", include("community.urls")),
    
    # Authentication URLs (for template-based views)
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    
    # Role-specific dashboard URLs
    path("patient/", views.patient_dashboard, name="patient_dashboard"),
    path("caregiver/", views.caregiver_dashboard, name="caregiver_dashboard"),
    path("clinician/", views.clinician_dashboard, name="clinician_dashboard"),
    path("clinician/add-patient/", views.add_patient, name="clinician_add_patient"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),

    # Caregiver: Add Patient flow
    path("caregiver/add-patient/", views.caregiver_add_patient, name="caregiver_add_patient"),
    path("caregiver/approve/<uuid:request_id>/", views.caregiver_approve_patient, name="caregiver_approve_patient"),
    path("caregiver/decline/<uuid:request_id>/", views.caregiver_decline_patient, name="caregiver_decline_patient"),
    path("caregiver/request/<uuid:patient_id>/", views.caregiver_request_patient, name="caregiver_request_patient"),
    path("caregiver/remove/<uuid:link_id>/", views.caregiver_remove_patient, name="caregiver_remove_patient"),

    # Patient: Browse and request caregivers
    path("patient/caregivers/", views.patient_caregivers, name="patient_caregivers"),
    path("patient/caregivers/browse/", views.patient_browse_caregivers, name="patient_browse_caregivers"),
    path("patient/caregivers/request/<uuid:caregiver_id>/", views.patient_request_caregiver, name="patient_request_caregiver"),
    path("patient/caregiver-requests/", views.patient_caregiver_requests, name="patient_caregiver_requests"),
    path("patient/caregiver-requests/<uuid:link_id>/approve/", views.patient_approve_caregiver, name="patient_approve_caregiver"),
    path("patient/caregiver-requests/<uuid:link_id>/decline/", views.patient_decline_caregiver, name="patient_decline_caregiver"),
    path("patient/caregivers/<uuid:link_id>/remove/", views.patient_remove_caregiver, name="patient_remove_caregiver"),
    
    # Patient: Browse and request clinicians
    path("patient/clinicians/", views.patient_clinicians, name="patient_clinicians"),
    path("patient/clinicians/browse/", views.patient_browse_clinicians, name="patient_browse_clinicians"),
    path("patient/clinicians/request/<uuid:clinician_id>/", views.patient_request_clinician, name="patient_request_clinician"),
    path("patient/clinicians/<uuid:link_id>/remove/", views.patient_remove_clinician, name="patient_remove_clinician"),
    path("patient/clinician-requests/", views.patient_clinician_requests, name="patient_clinician_requests"),
    
    # Clinician: Handle patient requests
    path("clinician/patient-requests/<uuid:request_id>/approve/", views.clinician_approve_patient, name="clinician_approve_patient"),
    path("clinician/patient-requests/<uuid:request_id>/decline/", views.clinician_decline_patient, name="clinician_decline_patient"),
    path("clinician/request/<uuid:patient_id>/", views.clinician_request_patient, name="clinician_request_patient"),
    
    # Clinician: Patient management actions
    path("clinician/patient/<uuid:patient_id>/overview/", views.clinician_patient_overview, name="clinician_patient_overview"),
    path("clinician/patient/<uuid:patient_id>/prescribe/", views.clinician_prescribe_medication, name="clinician_prescribe_medication"),
    path("clinician/patient/<uuid:patient_id>/message/", views.clinician_message_patient, name="clinician_message_patient"),
    
    # Caregiver alerts
    path("caregiver/alerts/", views.caregiver_alerts_list, name="caregiver_alerts"),
    path("caregiver/alerts/unread-count/", views.caregiver_alerts_unread_count, name="caregiver_alerts_unread_count"),
    path("caregiver/alerts/<uuid:alert_id>/read/", views.caregiver_alert_mark_read, name="caregiver_alert_mark_read"),
    path("caregiver/alerts/mark-all-read/", views.caregiver_alert_mark_all_read, name="caregiver_alert_mark_all_read"),
    
    # Clinician alerts
    path("clinician/alerts/", views.clinician_alerts_list, name="clinician_alerts"),
    path("clinician/alerts/<uuid:alert_id>/read/", views.mark_alert_read, name="clinician_alert_mark_read"),
    
    # Care scheduling
    path("caregiver/schedule/", views.caregiver_schedule_list, name="caregiver_schedule"),
    path("caregiver/schedule/create/", views.caregiver_schedule_create, name="caregiver_schedule_create"),
    path("caregiver/schedule/<uuid:appointment_id>/", views.caregiver_schedule_detail, name="caregiver_schedule_detail"),
    path("caregiver/schedule/<uuid:appointment_id>/confirm/", views.caregiver_schedule_confirm, name="caregiver_schedule_confirm"),
    path("caregiver/schedule/<uuid:appointment_id>/cancel/", views.caregiver_schedule_cancel, name="caregiver_schedule_cancel"),
    path("caregiver/schedule/api/events/", views.caregiver_schedule_api_events, name="caregiver_schedule_api_events"),
    
    # Patient monitoring
    path("caregiver/patients/", views.caregiver_patients_list, name="caregiver_patients"),
    path("caregiver/patient/<uuid:patient_id>/status/", views.caregiver_patient_status, name="caregiver_patient_status"),
    
    # Clinician: Quick Actions
    path("clinician/patients/", views.clinician_patients_list, name="clinician_patients_list"),
    path("clinician/analytics/", views.clinician_analytics, name="clinician_analytics"),
    path("clinician/treatment-plans/", views.clinician_treatment_plans, name="clinician_treatment_plans"),
    path("clinician/patient/<uuid:patient_id>/treatment-plan/", views.clinician_patient_treatment_plan, name="clinician_patient_treatment_plan"),
    
    # Clinician: Appointment Management
    path("clinician/schedule/", views.clinician_schedule_list, name="clinician_schedule"),
    path("clinician/schedule/create/", views.clinician_schedule_create, name="clinician_schedule_create"),
    path("clinician/schedule/<uuid:appointment_id>/", views.clinician_schedule_detail, name="clinician_schedule_detail"),
    path("clinician/schedule/<uuid:appointment_id>/confirm/", views.clinician_schedule_confirm, name="clinician_schedule_confirm"),
    path("clinician/schedule/<uuid:appointment_id>/cancel/", views.clinician_schedule_cancel, name="clinician_schedule_cancel"),
    path("clinician/schedule/api/events/", views.clinician_schedule_api_events, name="clinician_schedule_api_events"),
]

# Serve media and static files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
