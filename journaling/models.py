"""
Journaling and Logging Models

Implements voice/text journaling, symptom tracking,
and AI-powered summaries for MS Companion.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from data_security.models import EncryptedTextField, EncryptedCharField, EncryptedJSONField
import uuid
from datetime import datetime
from django.utils import timezone


class JournalEntry(models.Model):
    """
    Main journal entry model for user's daily logs.
    Supports both text and voice entries with AI analysis.
    """
    
    class EntryType(models.TextChoices):
        TEXT = 'text', 'Text Entry'
        VOICE = 'voice', 'Voice Entry'
        IMAGE = 'image', 'Image Entry'
        MIXED = 'mixed', 'Mixed Entry'
    
    class MoodLevel(models.TextChoices):
        VERY_LOW = '1', 'Very Low'
        LOW = '2', 'Low'
        NEUTRAL = '3', 'Neutral'
        GOOD = '4', 'Good'
        VERY_GOOD = '5', 'Very Good'
    
    class EnergyLevel(models.TextChoices):
        VERY_LOW = '1', 'Very Low'
        LOW = '2', 'Low'
        NEUTRAL = '3', 'Neutral'
        HIGH = '4', 'High'
        VERY_HIGH = '5', 'Very High'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='journal_entries'
    )
    
    # Entry details
    entry_type = models.CharField(
        max_length=10,
        choices=EntryType.choices,
        default=EntryType.TEXT
    )
    title = models.CharField(max_length=200, blank=True)
    content = EncryptedTextField(help_text="Main journal entry content")
    
    # Voice recording (if applicable)
    audio_file = models.FileField(
        upload_to='journal_audio/%Y/%m/%d/',
        blank=True,
        null=True
    )
    audio_duration = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text="Duration in seconds"
    )
    transcription = EncryptedTextField(blank=True)
    transcription_confidence = models.FloatField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    
    # Image support (if applicable)
    image_file = models.ImageField(
        upload_to='journal_images/%Y/%m/%d/',
        blank=True,
        null=True,
        help_text="Image file for image entries"
    )
    image_caption = EncryptedTextField(
        blank=True,
        help_text="Caption or description for the image"
    )
    
    # Mood and energy tracking
    mood_level = models.CharField(
        max_length=1,
        choices=MoodLevel.choices,
        blank=True,
        null=True
    )
    energy_level = models.CharField(
        max_length=1,
        choices=EnergyLevel.choices,
        blank=True,
        null=True
    )
    
    # Symptom tracking
    symptoms = EncryptedJSONField(
        blank=True,
        null=True,
        help_text="Symptom data with severity levels"
    )
    symptom_severity = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Overall symptom severity (1-10)"
    )
    
    # Triggers and treatments
    triggers = EncryptedJSONField(
        blank=True,
        null=True,
        help_text="Identified triggers for symptoms"
    )
    treatments = EncryptedJSONField(
        blank=True,
        null=True,
        help_text="Treatments or medications taken"
    )
    
    # MS-specific tracking
    mobility_level = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Mobility level (1-10, 10 being best)"
    )
    cognitive_fog = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Cognitive fog level (1-10, 1 being worst)"
    )
    sleep_quality = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Sleep quality (1-10, 10 being best)"
    )
    stress_level = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Stress level (1-10, 10 being highest)"
    )
    weather_impact = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Weather impact on symptoms (1-10, 10 being worst)"
    )
    medication_effectiveness = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Medication effectiveness (1-10, 10 being most effective)"
    )
    
    # Optional symptom tracking integration
    include_symptoms = models.BooleanField(
        default=False,
        help_text="Whether this journal entry includes symptom tracking"
    )
    linked_symptom_entry = models.ForeignKey(
        'SymptomEntry',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='linked_journal_entry',
        help_text="Optional link to symptom entry for comprehensive tracking"
    )
    
    # Tags and categories
    tags = models.JSONField(
        blank=True,
        null=True,
        help_text="User-defined tags for categorization"
    )
    categories = models.JSONField(
        blank=True,
        null=True,
        help_text="Predefined categories (fatigue, pain, etc.)"
    )
    
    # AI Analysis
    ai_summary = EncryptedTextField(blank=True)
    ai_insights = EncryptedJSONField(
        blank=True,
        null=True,
        help_text="AI-generated insights and patterns"
    )
    ai_sentiment = models.CharField(
        max_length=20,
        blank=True,
        choices=[
            ('positive', 'Positive'),
            ('negative', 'Negative'),
            ('neutral', 'Neutral'),
            ('mixed', 'Mixed')
        ]
    )
    ai_confidence = models.FloatField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    
    # Privacy and sharing
    is_private = models.BooleanField(default=True)
    share_with_caregivers = models.BooleanField(default=False)
    share_with_clinicians = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    entry_date = models.DateField(help_text="Date of the journal entry")
    entry_time = models.TimeField(help_text="Time of the journal entry")
    
    class Meta:
        db_table = 'journal_entry'
        verbose_name = 'Journal Entry'
        verbose_name_plural = 'Journal Entries'
        ordering = ['-entry_date', '-entry_time']
        indexes = [
            models.Index(fields=['user', 'entry_date']),
            models.Index(fields=['entry_type', 'created_at']),
            models.Index(fields=['mood_level', 'entry_date']),
            models.Index(fields=['symptom_severity', 'entry_date']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.entry_date} - {self.title or 'Untitled'}"
    
    @property
    def entry_datetime(self):
        """Combine entry_date and entry_time into a datetime."""
        return datetime.combine(self.entry_date, self.entry_time)
    
    @property
    def has_audio(self):
        """Check if entry has audio content."""
        return bool(self.audio_file and self.audio_file.name)
    
    @property
    def has_ai_analysis(self):
        """Check if entry has AI analysis."""
        return bool(self.ai_summary or self.ai_insights)


class SymptomCategory(models.Model):
    """
    Predefined symptom categories for consistent tracking.
    Helps users categorize their symptoms systematically.
    """
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Category details
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    color = models.CharField(max_length=7, blank=True, help_text="Hex color code")
    
    # Category metadata
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'symptom_category'
        verbose_name = 'Symptom Category'
        verbose_name_plural = 'Symptom Categories'
        ordering = ['sort_order', 'name']
    
    def __str__(self):
        return self.name


class ReminderSetting(models.Model):
    """
    User reminder settings for journaling.
    Supports multiple reminder types and schedules.
    """
    
    class ReminderType(models.TextChoices):
        DAILY = 'daily', 'Daily'
        WEEKLY = 'weekly', 'Weekly'
        CUSTOM = 'custom', 'Custom'
    
    class ReminderMethod(models.TextChoices):
        EMAIL = 'email', 'Email'
        PUSH = 'push', 'Push Notification'
        SMS = 'sms', 'SMS'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='reminder_settings'
    )
    
    # Reminder details
    reminder_type = models.CharField(
        max_length=10,
        choices=ReminderType.choices,
        default=ReminderType.DAILY
    )
    reminder_method = models.CharField(
        max_length=10,
        choices=ReminderMethod.choices,
        default=ReminderMethod.EMAIL
    )
    
    # Schedule settings
    time = models.TimeField(help_text="Time to send reminder")
    days_of_week = models.JSONField(
        blank=True,
        null=True,
        help_text="Days of week for weekly reminders (0=Monday, 6=Sunday)"
    )
    custom_schedule = models.JSONField(
        blank=True,
        null=True,
        help_text="Custom schedule configuration"
    )
    
    # Message settings
    message_template = models.TextField(
        blank=True,
        help_text="Custom message template"
    )
    is_active = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'reminder_setting'
        verbose_name = 'Reminder Setting'
        verbose_name_plural = 'Reminder Settings'
        unique_together = ['user', 'reminder_type', 'reminder_method']
    
    def __str__(self):
        return f"{self.user.email} - {self.get_reminder_type_display()} {self.get_reminder_method_display()}"


class JournalShareLink(models.Model):
    """
    Secure sharing links for journal entries.
    Implements time-limited, password-protected sharing.
    """
    
    class ShareType(models.TextChoices):
        CAREGIVER = 'caregiver', 'Caregiver'
        CLINICIAN = 'clinician', 'Clinician'
        FAMILY = 'family', 'Family Member'
        OTHER = 'other', 'Other'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='journal_share_links'
    )
    
    # Share details
    share_type = models.CharField(max_length=20, choices=ShareType.choices)
    recipient_email = models.EmailField(blank=True)
    recipient_name = models.CharField(max_length=100, blank=True)
    
    # Security settings
    access_token = models.CharField(max_length=100, unique=True)
    password = models.CharField(max_length=100, blank=True)
    expires_at = models.DateTimeField()
    max_views = models.PositiveIntegerField(blank=True, null=True)
    view_count = models.PositiveIntegerField(default=0)
    
    # Shared content
    journal_entries = models.ManyToManyField(
        JournalEntry,
        related_name='share_links'
    )
    
    # Access control
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_accessed = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'journal_share_link'
        verbose_name = 'Journal Share Link'
        verbose_name_plural = 'Journal Share Links'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Share Link - {self.user.email} to {self.recipient_email or 'Unknown'}"
    
    @property
    def is_expired(self):
        """Check if the share link has expired."""
        return datetime.now(timezone.utc) > self.expires_at
    
    @property
    def is_view_limit_reached(self):
        """Check if view limit has been reached."""
        if self.max_views:
            return self.view_count >= self.max_views
        return False
    
    @property
    def is_accessible(self):
        """Check if the share link is currently accessible."""
        return (
            self.is_active and
            not self.is_expired and
            not self.is_view_limit_reached
        )


class SymptomEntry(models.Model):
    """
    Dedicated model for symptom tracking entries.
    Can be linked to journal entries for comprehensive health tracking.
    """
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='symptom_entries'
    )
    
    # Optional link to journal entry
    journal_entry = models.ForeignKey(
        'JournalEntry',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='symptom_entries',
        help_text="Optional link to journal entry for comprehensive tracking"
    )
    
    # Symptom data
    symptoms = EncryptedJSONField(
        help_text="JSON object with symptom names and severity levels (1-10)"
    )
    overall_severity = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Overall symptom severity (1-10)"
    )
    
    # MS-specific tracking
    mobility_level = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        null=True,
        blank=True,
        help_text="Mobility level (1-10)"
    )
    cognitive_fog = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        null=True,
        blank=True,
        help_text="Cognitive fog level (1-10)"
    )
    sleep_quality = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        null=True,
        blank=True,
        help_text="Sleep quality (1-10)"
    )
    stress_level = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        null=True,
        blank=True,
        help_text="Stress level (1-10)"
    )
    weather_impact = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        null=True,
        blank=True,
        help_text="Weather impact on symptoms (1-10)"
    )
    medication_effectiveness = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        null=True,
        blank=True,
        help_text="Medication effectiveness (1-10)"
    )
    
    # Additional context
    notes = EncryptedTextField(
        blank=True,
        help_text="Additional notes about symptoms"
    )
    triggers = EncryptedJSONField(
        blank=True,
        null=True,
        help_text="Potential triggers identified"
    )
    
    # Timestamps
    entry_date = models.DateField(default=timezone.now)
    entry_time = models.TimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-entry_date', '-entry_time']
        verbose_name = 'Symptom Entry'
        verbose_name_plural = 'Symptom Entries'
        indexes = [
            models.Index(fields=['user', 'entry_date']),
            models.Index(fields=['entry_date']),
            models.Index(fields=['overall_severity']),
        ]
    
    def __str__(self):
        return f"Symptom Entry - {self.user.username} - {self.entry_date} ({self.overall_severity}/10)"
    
    @property
    def symptom_count(self):
        """Return the number of symptoms tracked in this entry."""
        if self.symptoms:
            try:
                import json
                if isinstance(self.symptoms, str):
                    symptoms_dict = json.loads(self.symptoms)
                else:
                    symptoms_dict = self.symptoms
                return len(symptoms_dict)
            except (json.JSONDecodeError, TypeError):
                return 0
        return 0
    
    @property
    def most_severe_symptom(self):
        """Return the symptom with the highest severity level."""
        if self.symptoms:
            try:
                import json
                if isinstance(self.symptoms, str):
                    symptoms_dict = json.loads(self.symptoms)
                else:
                    symptoms_dict = self.symptoms
                
                if symptoms_dict:
                    return max(symptoms_dict.items(), key=lambda x: x[1])
            except (json.JSONDecodeError, TypeError, ValueError):
                pass
        return None