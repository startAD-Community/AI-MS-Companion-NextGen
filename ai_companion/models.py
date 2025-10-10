"""
AI Companion Models

Defines Django models for the AI Companion system including chat sessions,
messages, motivational nudges, and context preferences.
"""

import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class ChatSession(models.Model):
    """
    Chat session model for AI companion conversations.
    """
    
    class SessionType(models.TextChoices):
        INDIVIDUAL = 'individual', 'Individual Chat'
        GROUP = 'group', 'Group Chat'
        CRISIS = 'crisis', 'Crisis Support'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Session details
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='chat_sessions'
    )
    title = models.CharField(max_length=200, blank=True)
    session_type = models.CharField(
        max_length=20,
        choices=SessionType.choices,
        default=SessionType.INDIVIDUAL
    )
    
    # Group chat fields
    is_group_chat = models.BooleanField(default=False)
    group_name = models.CharField(max_length=200, blank=True)
    group_description = models.TextField(blank=True)
    
    # Participants (for group chats)
    participants = models.ManyToManyField(
        User,
        through='GroupChatParticipant',
        related_name='group_chat_sessions',
        blank=True
    )
    
    # Session status
    is_active = models.BooleanField(default=True)
    is_crisis_session = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_activity = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ai_chat_session'
        verbose_name = 'Chat Session'
        verbose_name_plural = 'Chat Sessions'
        ordering = ['-last_activity']
    
    def __str__(self):
        if self.is_group_chat:
            return f"Group Chat: {self.group_name or 'Unnamed Group'}"
        return f"Chat Session: {self.user.email}"
    
    def get_participants(self):
        """Get all participants in the group chat."""
        if self.is_group_chat:
            return self.participants.all()
        return [self.user]
    
    def add_participant(self, user, role='member'):
        """Add a participant to the group chat."""
        if self.is_group_chat:
            GroupChatParticipant.objects.get_or_create(
                session=self,
                user=user,
                defaults={'role': role}
            )
    
    def remove_participant(self, user):
        """Remove a participant from the group chat."""
        if self.is_group_chat:
            GroupChatParticipant.objects.filter(session=self, user=user).delete()


class GroupChatParticipant(models.Model):
    """
    Through model for group chat participants with roles.
    """
    
    class ParticipantRole(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        MODERATOR = 'moderator', 'Moderator'
        MEMBER = 'member', 'Member'
        OBSERVER = 'observer', 'Observer'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Relationships
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    
    # Participant details
    role = models.CharField(
        max_length=20,
        choices=ParticipantRole.choices,
        default=ParticipantRole.MEMBER
    )
    joined_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)
    
    # Permissions
    can_send_messages = models.BooleanField(default=True)
    can_add_participants = models.BooleanField(default=False)
    can_remove_participants = models.BooleanField(default=False)
    can_manage_session = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'ai_group_chat_participant'
        unique_together = ['session', 'user']
        verbose_name = 'Group Chat Participant'
        verbose_name_plural = 'Group Chat Participants'
    
    def __str__(self):
        return f"{self.user.email} in {self.session.group_name} ({self.role})"


class ChatMessage(models.Model):
    """
    Chat message model for AI companion conversations.
    """
    
    class MessageType(models.TextChoices):
        USER = 'user', 'User Message'
        AI = 'ai', 'AI Response'
        SYSTEM = 'system', 'System Message'
        CRISIS = 'crisis', 'Crisis Alert'
        NOTIFICATION = 'notification', 'Notification'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Message details
    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    message_type = models.CharField(
        max_length=20,
        choices=MessageType.choices
    )
    content = models.TextField()
    
    # Sender information
    sender = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_sent_messages'
    )
    
    # AI-specific fields
    ai_model = models.CharField(max_length=100, blank=True)
    ai_confidence = models.FloatField(null=True, blank=True)
    knowledge_sources = models.JSONField(null=True, blank=True)
    web_search_used = models.BooleanField(default=False)
    
    # Message metadata
    is_edited = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    # User feedback
    user_rating = models.IntegerField(
        null=True,
        blank=True,
        choices=[(i, i) for i in range(1, 6)]
    )
    user_feedback = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ai_chat_message'
        verbose_name = 'Chat Message'
        verbose_name_plural = 'Chat Messages'
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.get_message_type_display()}: {self.content[:50]}..."
    
    def mark_as_edited(self):
        """Mark message as edited."""
        self.is_edited = True
        self.edited_at = timezone.now()
        self.save(update_fields=['is_edited', 'edited_at'])
    
    def soft_delete(self):
        """Soft delete the message."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at'])


class MotivationalNudge(models.Model):
    """
    Motivational nudge model for AI companion.
    """
    
    class NudgeType(models.TextChoices):
        DAILY_CHECKIN = 'daily_checkin', 'Daily Check-in'
        EXERCISE_REMINDER = 'exercise_reminder', 'Exercise Reminder'
        MEDICATION_REMINDER = 'medication_reminder', 'Medication Reminder'
        POSITIVE_AFFIRMATION = 'positive_affirmation', 'Positive Affirmation'
        GOAL_REMINDER = 'goal_reminder', 'Goal Reminder'
        COMMUNITY_CONNECTION = 'community_connection', 'Community Connection'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Nudge details
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='motivational_nudges'
    )
    nudge_type = models.CharField(
        max_length=30,
        choices=NudgeType.choices
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    
    # Scheduling
    scheduled_for = models.DateTimeField()
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    
    # User interaction
    is_dismissed = models.BooleanField(default=False)
    dismissed_at = models.DateTimeField(null=True, blank=True)
    user_response = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ai_motivational_nudge'
        verbose_name = 'Motivational Nudge'
        verbose_name_plural = 'Motivational Nudges'
        ordering = ['-scheduled_for']
    
    def __str__(self):
        return f"{self.get_nudge_type_display()}: {self.title}"
    
    def mark_as_sent(self):
        """Mark nudge as sent."""
        self.is_sent = True
        self.sent_at = timezone.now()
        self.save(update_fields=['is_sent', 'sent_at'])
    
    def dismiss(self, user_response=''):
        """Dismiss the nudge."""
        self.is_dismissed = True
        self.dismissed_at = timezone.now()
        self.user_response = user_response
        self.save(update_fields=['is_dismissed', 'dismissed_at', 'user_response'])


class AIContextPreferences(models.Model):
    """
    User preferences for AI context access and data sharing.
    Controls what data the AI can access when processing @-mentions.
    """
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='ai_context_preferences'
    )
    
    # Data access permissions
    journal_access_enabled = models.BooleanField(
        default=False,
        help_text="Allow AI to access journal entries via @journal mentions"
    )
    symptoms_access_enabled = models.BooleanField(
        default=False,
        help_text="Allow AI to access symptom logs via @symptoms mentions"
    )
    medications_access_enabled = models.BooleanField(
        default=False,
        help_text="Allow AI to access medication logs via @medications mentions"
    )
    profile_access_enabled = models.BooleanField(
        default=True,
        help_text="Allow AI to access basic profile data via @profile mentions"
    )
    
    # Advanced settings
    auto_summarize_data = models.BooleanField(
        default=True,
        help_text="Automatically summarize large datasets for AI context"
    )
    include_metadata = models.BooleanField(
        default=True,
        help_text="Include timestamps and metadata in AI context"
    )
    
    # Privacy settings
    data_retention_days = models.PositiveIntegerField(
        default=30,
        help_text="Number of days to include in @-mention queries"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ai_context_preferences'
        verbose_name = 'AI Context Preferences'
        verbose_name_plural = 'AI Context Preferences'
    
    def __str__(self):
        return f"AI Context Preferences - {self.user.email}"
    
    def get_enabled_access_types(self):
        """Get list of enabled access types."""
        enabled = []
        if self.journal_access_enabled:
            enabled.append('journal')
        if self.symptoms_access_enabled:
            enabled.append('symptoms')
        if self.medications_access_enabled:
            enabled.append('medications')
        if self.profile_access_enabled:
            enabled.append('profile')
        return enabled
    
    def is_access_enabled(self, access_type):
        """Check if specific access type is enabled."""
        return getattr(self, f"{access_type}_access_enabled", False)


class PushNotification(models.Model):
    """
    Push notification model for in-app notifications.
    """
    
    class NotificationType(models.TextChoices):
        CRISIS_ALERT = 'crisis_alert', 'Crisis Alert'
        MESSAGE_RECEIVED = 'message_received', 'Message Received'
        GROUP_INVITE = 'group_invite', 'Group Invitation'
        APPOINTMENT_REMINDER = 'appointment_reminder', 'Appointment Reminder'
        MEDICATION_REMINDER = 'medication_reminder', 'Medication Reminder'
        SYSTEM_UPDATE = 'system_update', 'System Update'
        GENERAL = 'general', 'General Notification'
    
    class Priority(models.TextChoices):
        LOW = 'low', 'Low'
        NORMAL = 'normal', 'Normal'
        HIGH = 'high', 'High'
        URGENT = 'urgent', 'Urgent'
        CRITICAL = 'critical', 'Critical'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Notification details
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='push_notifications'
    )
    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices
    )
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.NORMAL
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    
    # Related objects
    related_session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications'
    )
    related_message = models.ForeignKey(
        ChatMessage,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications'
    )
    
    # Notification status
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    is_dismissed = models.BooleanField(default=False)
    dismissed_at = models.DateTimeField(null=True, blank=True)
    
    # Action data
    action_url = models.URLField(blank=True)
    action_text = models.CharField(max_length=100, blank=True)
    metadata = models.JSONField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    scheduled_for = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'ai_push_notification'
        verbose_name = 'Push Notification'
        verbose_name_plural = 'Push Notifications'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_notification_type_display()}: {self.title}"
    
    def mark_as_read(self):
        """Mark notification as read."""
        self.is_read = True
        self.read_at = timezone.now()
        self.save(update_fields=['is_read', 'read_at'])
    
    def dismiss(self):
        """Dismiss the notification."""
        self.is_dismissed = True
        self.dismissed_at = timezone.now()
        self.save(update_fields=['is_dismissed', 'dismissed_at'])
    
    def is_expired(self):
        """Check if notification has expired."""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False


class PublicAvailability(models.Model):
    """
    Model for users to make themselves publicly available for caregiving.
    """
    
    class AvailabilityStatus(models.TextChoices):
        AVAILABLE = 'available', 'Available'
        BUSY = 'busy', 'Busy'
        UNAVAILABLE = 'unavailable', 'Unavailable'
        OFFLINE = 'offline', 'Offline'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # User details
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='public_availability'
    )
    
    # Availability settings
    is_publicly_available = models.BooleanField(
        default=False,
        help_text="Make this user visible to other users for caregiving"
    )
    status = models.CharField(
        max_length=20,
        choices=AvailabilityStatus.choices,
        default=AvailabilityStatus.OFFLINE
    )
    
    # Profile information
    display_name = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    specializations = models.JSONField(default=list, blank=True)
    experience_years = models.PositiveIntegerField(null=True, blank=True)
    
    # Contact preferences
    allow_direct_messages = models.BooleanField(default=True)
    allow_group_invites = models.BooleanField(default=True)
    preferred_contact_method = models.CharField(
        max_length=20,
        choices=[
            ('email', 'Email'),
            ('in_app', 'In-App Message'),
            ('both', 'Both')
        ],
        default='in_app'
    )
    
    # Availability schedule
    timezone = models.CharField(max_length=50, default='UTC')
    available_hours = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_seen = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ai_public_availability'
        verbose_name = 'Public Availability'
        verbose_name_plural = 'Public Availabilities'
    
    def __str__(self):
        return f"Public Availability - {self.user.email}"
    
    def set_status(self, status):
        """Set availability status."""
        self.status = status
        self.last_seen = timezone.now()
        self.save(update_fields=['status', 'last_seen'])
    
    def is_available_now(self):
        """Check if user is currently available."""
        return (
            self.is_publicly_available and
            self.status in [self.AvailabilityStatus.AVAILABLE, self.AvailabilityStatus.BUSY]
        )