"""
AI Companion URL Configuration
"""

from django.urls import path
from . import views, group_chat_views

app_name = 'ai_companion'

urlpatterns = [
    # Individual chat
    path('', views.chat, name='chat'),
    path('test/', views.chat_test, name='chat_test'),
    path('send-message/', views.send_message, name='send_message'),
    path('update-context-settings/', views.update_context_settings, name='update_context_settings'),
    path('load-more-messages/<uuid:session_id>/', views.load_more_messages, name='load_more_messages'),
    path('nudges/', views.nudges, name='nudges'),
    
    # Group chat functionality
    path('group-chats/', group_chat_views.group_chat_list, name='group_chat_list'),
    path('create-group-chat/', group_chat_views.create_group_chat, name='create_group_chat'),
    path('add-participant/<uuid:session_id>/', group_chat_views.add_group_participant, name='add_group_participant'),
    
    # Caregiver/Clinician discovery
    path('discover-caregivers/', group_chat_views.discover_caregivers, name='discover_caregivers'),
    path('update-availability/', group_chat_views.update_public_availability, name='update_public_availability'),
    
    # Notifications
    path('notifications/', group_chat_views.get_notifications, name='get_notifications'),
    path('notifications/<uuid:notification_id>/read/', group_chat_views.mark_notification_read, name='mark_notification_read'),
    path('notifications/<uuid:notification_id>/dismiss/', group_chat_views.dismiss_notification, name='dismiss_notification'),
    path('notification-stats/', group_chat_views.notification_stats, name='notification_stats'),
]
