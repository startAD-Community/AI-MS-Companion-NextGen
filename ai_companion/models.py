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
    
    # Enhanced AI fields
    referenced_data = models.JSONField(
        blank=True,
        null=True,
        help_text="Data referenced via @-mentions"
    )
    agent_path = models.JSONField(
        blank=True,
        null=True,
        help_text="List of agents that processed this message"
    )
    web_search_used = models.BooleanField(
        default=False,
        help_text="Whether web search was used"
    )
    knowledge_sources = models.JSONField(
        blank=True,
        null=True,
        help_text="Sources and citations from knowledge base"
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


class AIAgentLog(models.Model):
    """
    Logs for AI agent invocations and performance tracking.
    """
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Session and message reference
    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name='agent_logs'
    )
    message = models.ForeignKey(
        ChatMessage,
        on_delete=models.CASCADE,
        related_name='agent_logs',
        null=True,
        blank=True
    )
    
    # Agent details
    agent_name = models.CharField(max_length=50, help_text="Name of the agent")
    agent_type = models.CharField(max_length=50, help_text="Type of agent (safety, knowledge, etc.)")
    
    # Processing details
    input_data = models.JSONField(
        blank=True,
        null=True,
        help_text="Input data provided to agent"
    )
    output_data = models.JSONField(
        blank=True,
        null=True,
        help_text="Output data from agent"
    )
    
    # Performance metrics
    processing_time_ms = models.FloatField(
        blank=True,
        null=True,
        help_text="Processing time in milliseconds"
    )
    token_usage = models.JSONField(
        blank=True,
        null=True,
        help_text="Token usage by model"
    )
    confidence_score = models.FloatField(
        blank=True,
        null=True,
        help_text="Agent confidence score"
    )
    
    # Status and errors
    status = models.CharField(
        max_length=20,
        choices=[
            ('success', 'Success'),
            ('error', 'Error'),
            ('timeout', 'Timeout'),
            ('cancelled', 'Cancelled')
        ],
        default='success'
    )
    error_message = models.TextField(
        blank=True,
        help_text="Error message if status is error"
    )
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'ai_agent_log'
        verbose_name = 'AI Agent Log'
        verbose_name_plural = 'AI Agent Logs'
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['session', 'agent_name']),
            models.Index(fields=['agent_type', 'status']),
            models.Index(fields=['started_at']),
        ]
    
    def __str__(self):
        return f"{self.agent_name} - {self.session.session_id} - {self.get_status_display()}"
    
    @property
    def duration_seconds(self):
        """Get processing duration in seconds."""
        if self.completed_at and self.started_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None