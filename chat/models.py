"""
Chat models for real-time messaging between Patients, Caregivers, and Clinicians.
"""

from django.db import models
from django.contrib.auth import get_user_model
import uuid

User = get_user_model()


class ChatRoom(models.Model):
    """
    Represents a chat room between two users.
    Auto-created when first message is sent between linked users.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participant_1 = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='chat_rooms_as_p1'
    )
    participant_2 = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='chat_rooms_as_p2'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    last_message_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'chat_room'
        unique_together = [('participant_1', 'participant_2')]
        indexes = [
            models.Index(fields=['participant_1', 'last_message_at']),
            models.Index(fields=['participant_2', 'last_message_at']),
        ]
        ordering = ['-last_message_at']
    
    def __str__(self):
        return f"Chat between {self.participant_1.email} and {self.participant_2.email}"
    
    def get_other_participant(self, user):
        """Get the other participant in the chat room."""
        if user == self.participant_1:
            return self.participant_2
        elif user == self.participant_2:
            return self.participant_1
        return None
    
    def get_unread_count(self, user):
        """Get the number of unread messages for a specific user."""
        return self.messages.exclude(
            sender=user
        ).filter(
            is_read=False
        ).count()


class ChatMessage(models.Model):
    """
    Represents a message in a chat room.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(
        ChatRoom, 
        on_delete=models.CASCADE, 
        related_name='messages'
    )
    sender = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='sent_messages'
    )
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'real_time_chat_message'
        ordering = ['timestamp']
        indexes = [
            models.Index(fields=['room', 'timestamp']),
            models.Index(fields=['sender', 'timestamp']),
        ]
    
    def __str__(self):
        return f"Message from {self.sender.email} at {self.timestamp}"
