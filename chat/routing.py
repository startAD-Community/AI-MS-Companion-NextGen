"""
WebSocket URL routing for chat functionality.
"""

from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/chat/(?P<other_user_id>[0-9a-f-]+)/$', consumers.ChatConsumer.as_asgi()),
]

