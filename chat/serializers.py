"""
Serializers for chat API endpoints.
"""

from rest_framework import serializers
from .models import ChatRoom, ChatMessage
from django.contrib.auth import get_user_model

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user information in chat context."""
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role']


class ChatMessageSerializer(serializers.ModelSerializer):
    """Serializer for chat messages."""
    sender = UserSerializer(read_only=True)
    
    class Meta:
        model = ChatMessage
        fields = ['id', 'sender', 'message', 'timestamp', 'is_read']
        read_only_fields = ['id', 'timestamp']


class ChatRoomSerializer(serializers.ModelSerializer):
    """Serializer for chat rooms with additional context."""
    participant_1 = UserSerializer(read_only=True)
    participant_2 = UserSerializer(read_only=True)
    other_participant = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    
    class Meta:
        model = ChatRoom
        fields = [
            'id', 'participant_1', 'participant_2', 'other_participant',
            'created_at', 'last_message_at', 'last_message', 'unread_count'
        ]
        read_only_fields = ['id', 'created_at', 'last_message_at']
    
    def get_other_participant(self, obj):
        """Get the other participant in the chat room."""
        request = self.context.get('request')
        if request and request.user:
            other = obj.get_other_participant(request.user)
            if other:
                return UserSerializer(other).data
        return None
    
    def get_last_message(self, obj):
        """Get the last message in the chat room."""
        last_msg = obj.messages.last()
        if last_msg:
            return ChatMessageSerializer(last_msg).data
        return None
    
    def get_unread_count(self, obj):
        """Get the number of unread messages for the current user."""
        request = self.context.get('request')
        if request and request.user:
            return obj.get_unread_count(request.user)
        return 0
