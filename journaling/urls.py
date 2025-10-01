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
]
