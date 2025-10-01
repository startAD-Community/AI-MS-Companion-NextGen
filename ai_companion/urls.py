"""
AI Companion URL Configuration
"""

from django.urls import path
from . import views

app_name = 'ai_companion'

urlpatterns = [
    path('', views.chat, name='chat'),
    path('send-message/', views.send_message, name='send_message'),
    path('nudges/', views.nudges, name='nudges'),
    path('nudge/<uuid:nudge_id>/', views.nudge_detail, name='nudge_detail'),
]
