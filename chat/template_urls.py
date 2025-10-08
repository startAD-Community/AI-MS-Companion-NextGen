"""
URL patterns for chat template views.
"""

from django.urls import path
from . import template_views

urlpatterns = [
    path('', template_views.chat_list_view, name='chat_list'),
    path('<uuid:other_user_id>/', template_views.chat_room_view, name='chat_room'),
    path('api/rooms/', template_views.get_chat_rooms_api, name='chat_rooms_api'),
]

