"""
URL patterns for chat API endpoints.
"""

from django.urls import path
from . import views

urlpatterns = [
    path('rooms/', views.ChatRoomListView.as_view(), name='chat_room_list'),
    path('rooms/<uuid:room_id>/messages/', views.ChatMessageListView.as_view(), name='chat_messages'),
    path('rooms/<uuid:room_id>/mark-read/', views.mark_messages_read, name='mark_messages_read'),
    path('linked-users/', views.get_linked_users, name='get_linked_users'),
]

