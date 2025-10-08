"""
Journaling URL Configuration
"""

from django.urls import path
from . import views

app_name = 'journaling'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('new/', views.new_entry, name='new_entry'),
    path('entry/<uuid:entry_id>/', views.view_entry, name='view_entry'),
    path('entry/<uuid:entry_id>/edit/', views.edit_entry, name='edit_entry'),
    path('entry/<uuid:entry_id>/delete/', views.delete_entry, name='delete_entry'),
    path('symptoms/', views.symptoms, name='symptoms'),
    path('symptoms/log/', views.log_symptoms, name='log_symptoms'),
    path('analytics/', views.analytics, name='analytics'),
    
    # Medication Management URLs
    path('medications/', views.medication_dashboard, name='medication_dashboard'),
    path('medications/add/', views.medication_add, name='medication_add'),
    path('medications/<uuid:medication_id>/', views.medication_detail, name='medication_detail'),
    path('medications/<uuid:medication_id>/edit/', views.medication_edit, name='medication_edit'),
    path('medications/<uuid:medication_id>/delete/', views.medication_delete, name='medication_delete'),
    path('medications/<uuid:medication_id>/log-dose/', views.medication_log_dose, name='medication_log_dose'),
    path('medications/<uuid:medication_id>/log-side-effect/', views.medication_log_side_effect, name='medication_log_side_effect'),
    path('medications/<uuid:medication_id>/log-effectiveness/', views.medication_log_effectiveness, name='medication_log_effectiveness'),
]
