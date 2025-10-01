"""
AI Companion and Motivational Support Models

Implements conversational AI, motivational nudges,
and routine guidance for MS Companion.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from data_security.models import EncryptedTextField, EncryptedJSONField
import uuid
from datetime import datetime, timezone


class ChatSession(models.Model):
    """
    Chat session model for AI companion conversations.
    Tracks conversation context and user interactions.
    """
    
    class SessionStatus(models.TextChoices):
        ACTIVE = 'active', 'Active'
        PAUSED = 'paused', 'Paused'
        ENDED = 'ended', 'Ended'
        EXPIRED = 'expired', 'Expired'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='chat_sessions'
    )
    
    # Session details
    session_id = models.CharField(max_length=100, unique=True)
    title = models.CharField(max_length=200, blank=True)
    status = models.CharField(
        max_length=20,
        choices=SessionStatus.choices,
        default=SessionStatus.ACTIVE
    )
    
    # Context and memory
    context = EncryptedJSONField(
        blank=True,
        null=True,
        help_text="Session context and user state"
    )
    memory_summary = EncryptedTextField(
        blank=True,
        help_text="AI-generated memory summary of the session"
    )
    
    # Session metadata
    message_count = models.PositiveIntegerField(default=0)
    last_activity = models.DateTimeField(auto_now=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'chat_session'
        verbose_name = 'Chat Session'
        verbose_name_plural = 'Chat Sessions'
        ordering = ['-last_activity']
    
    def __str__(self):
        return f"Chat Session - {self.user.email} - {self.session_id}"


class ChatMessage(models.Model):
    """
    Individual chat messages within a session.
    Stores both user and AI messages with metadata.
    """
    
    class MessageType(models.TextChoices):
        USER = 'user', 'User Message'
        AI = 'ai', 'AI Response'
        SYSTEM = 'system', 'System Message'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    
    # Message details
    message_type = models.CharField(
        max_length=10,
        choices=MessageType.choices
    )
    content = EncryptedTextField(help_text="Message content")
    
    # AI-specific fields
    ai_model = models.CharField(max_length=50, blank=True)
    ai_confidence = models.FloatField(
        blank=True,
        null=True,
        help_text="AI confidence score (0.0-1.0)"
    )
    
    # User feedback
    user_rating = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="User rating (1-5 stars)"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'chat_message'
        verbose_name = 'Chat Message'
        verbose_name_plural = 'Chat Messages'
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.get_message_type_display()} - {self.session.session_id}"


class MotivationalNudge(models.Model):
    """
    Daily motivational nudges and reminders.
    AI-generated personalized messages for user encouragement.
    """
    
    class NudgeType(models.TextChoices):
        DAILY_MOTIVATION = 'daily_motivation', 'Daily Motivation'
        JOURNAL_REMINDER = 'journal_reminder', 'Journal Reminder'
        ROUTINE_SUGGESTION = 'routine_suggestion', 'Routine Suggestion'
        SYMPTOM_CHECK = 'symptom_check', 'Symptom Check'
    
    class NudgeStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        SENT = 'sent', 'Sent'
        DELIVERED = 'delivered', 'Delivered'
        READ = 'read', 'Read'
        FAILED = 'failed', 'Failed'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='motivational_nudges'
    )
    
    # Nudge details
    nudge_type = models.CharField(
        max_length=30,
        choices=NudgeType.choices
    )
    title = models.CharField(max_length=200)
    message = EncryptedTextField(help_text="Nudge message content")
    
    # Scheduling
    scheduled_for = models.DateTimeField(help_text="When to send the nudge")
    status = models.CharField(
        max_length=20,
        choices=NudgeStatus.choices,
        default=NudgeStatus.PENDING
    )
    
    # User interaction
    user_rating = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'motivational_nudge'
        verbose_name = 'Motivational Nudge'
        verbose_name_plural = 'Motivational Nudges'
        ordering = ['-scheduled_for']
    
    def __str__(self):
        return f"{self.get_nudge_type_display()} - {self.user.email}"