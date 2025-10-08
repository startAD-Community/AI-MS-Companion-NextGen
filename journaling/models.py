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


class Medication(models.Model):
    """
    Medication prescriptions and schedules for MS patients.
    Tracks medication details, dosing schedules, and prescription information.
    """
    
    class Frequency(models.TextChoices):
        DAILY = 'daily', 'Daily'
        TWICE_DAILY = 'twice_daily', 'Twice Daily'
        THREE_TIMES_DAILY = 'three_times_daily', 'Three Times Daily'
        FOUR_TIMES_DAILY = 'four_times_daily', 'Four Times Daily'
        WEEKLY = 'weekly', 'Weekly'
        TWICE_WEEKLY = 'twice_weekly', 'Twice Weekly'
        MONTHLY = 'monthly', 'Monthly'
        AS_NEEDED = 'as_needed', 'As Needed'
    
    class Form(models.TextChoices):
        TABLET = 'tablet', 'Tablet'
        CAPSULE = 'capsule', 'Capsule'
        INJECTION = 'injection', 'Injection'
        LIQUID = 'liquid', 'Liquid'
        CREAM = 'cream', 'Cream'
        PATCH = 'patch', 'Patch'
        INHALER = 'inhaler', 'Inhaler'
        DROPS = 'drops', 'Drops'
        OTHER = 'other', 'Other'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='medications'
    )
    
    # Medication details
    name = EncryptedCharField(max_length=200, help_text="Medication name")
    dosage = models.CharField(max_length=100, help_text="Dosage amount (e.g., 30mg, 0.5ml)")
    form = models.CharField(
        max_length=20,
        choices=Form.choices,
        default=Form.TABLET
    )
    
    # Dosing schedule
    frequency = models.CharField(
        max_length=30,
        choices=Frequency.choices,
        default=Frequency.DAILY
    )
    times = models.JSONField(
        default=list,
        help_text="Times to take medication (e.g., ['08:00', '20:00'])"
    )
    days_of_week = models.JSONField(
        blank=True,
        null=True,
        help_text="Days of week (0=Monday, 6=Sunday) for weekly medications"
    )
    
    # Prescription details
    instructions = EncryptedTextField(
        blank=True,
        help_text="Special instructions (e.g., 'Take with food')"
    )
    prescriber_name = EncryptedCharField(
        max_length=200,
        blank=True,
        help_text="Doctor or prescriber name"
    )
    prescription_date = models.DateField(
        blank=True,
        null=True,
        help_text="Date medication was prescribed"
    )
    
    # Schedule dates
    start_date = models.DateField(help_text="When to start taking this medication")
    end_date = models.DateField(
        blank=True,
        null=True,
        help_text="When to stop taking this medication (if applicable)"
    )
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'medication'
        verbose_name = 'Medication'
        verbose_name_plural = 'Medications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['start_date', 'end_date']),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.dosage} ({self.get_frequency_display()})"
    
    @property
    def is_current(self):
        """Check if medication is currently active and within date range."""
        if not self.is_active:
            return False
        
        today = timezone.now().date()
        if self.start_date and today < self.start_date:
            return False
        if self.end_date and today > self.end_date:
            return False
        
        return True
    
    @property
    def next_dose_time(self):
        """Calculate next scheduled dose time."""
        if not self.is_current:
            return None
        
        # This would need more complex logic based on frequency and times
        # For now, return a simple implementation
        return timezone.now()
    
    def get_today_scheduled_times(self):
        """Get all scheduled dose times for today."""
        if not self.is_current:
            return []
        
        today = timezone.now().date()
        scheduled_times = []
        
        # Check if today is a valid day for this medication
        if self.frequency in ['daily', 'twice_daily', 'three_times_daily', 'four_times_daily']:
            # Daily medications - use the times array
            for time_str in self.times:
                try:
                    hour, minute = map(int, time_str.split(':'))
                    scheduled_time = timezone.datetime.combine(today, timezone.time(hour, minute))
                    scheduled_times.append(scheduled_time)
                except (ValueError, AttributeError):
                    continue
        elif self.frequency in ['weekly', 'twice_weekly'] and self.days_of_week:
            # Weekly medications - check if today is a scheduled day
            today_weekday = today.weekday()  # Monday = 0, Sunday = 6
            if today_weekday in self.days_of_week:
                for time_str in self.times:
                    try:
                        hour, minute = map(int, time_str.split(':'))
                        scheduled_time = timezone.datetime.combine(today, timezone.time(hour, minute))
                        scheduled_times.append(scheduled_time)
                    except (ValueError, AttributeError):
                        continue
        
        return sorted(scheduled_times)
    
    def get_today_dose_status(self):
        """Get today's dose status for this medication."""
        today = timezone.now().date()
        scheduled_times = self.get_today_scheduled_times()
        
        # Get today's logs for this medication
        today_logs = MedicationLog.objects.filter(
            medication=self,
            actual_time__date=today,
            log_type__in=['dose_taken', 'dose_missed']
        ).order_by('actual_time')
        
        # Count doses taken and missed
        doses_taken = today_logs.filter(log_type='dose_taken').count()
        doses_missed = today_logs.filter(log_type='dose_missed').count()
        
        return {
            'scheduled_count': len(scheduled_times),
            'taken_count': doses_taken,
            'missed_count': doses_missed,
            'remaining_count': len(scheduled_times) - doses_taken - doses_missed,
            'scheduled_times': scheduled_times,
            'logs': today_logs
        }
    
    def is_dose_time_valid(self, dose_time, margin_minutes=15):
        """Check if a dose time is within the scheduled time margin."""
        scheduled_times = self.get_today_scheduled_times()
        dose_datetime = dose_time
        
        for scheduled_time in scheduled_times:
            time_diff = abs((dose_datetime - scheduled_time).total_seconds())
            if time_diff <= margin_minutes * 60:  # Convert minutes to seconds
                return True, scheduled_time
        
        return False, None


class MedicationLog(models.Model):
    """
    Logs for medication doses taken, missed, and side effects.
    Combines dose tracking and side effect reporting in one table.
    """
    
    class LogType(models.TextChoices):
        DOSE_TAKEN = 'dose_taken', 'Dose Taken'
        DOSE_MISSED = 'dose_missed', 'Dose Missed'
        SIDE_EFFECT = 'side_effect', 'Side Effect'
        EFFECTIVENESS = 'effectiveness', 'Effectiveness Rating'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    medication = models.ForeignKey(
        Medication,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='medication_logs'
    )
    
    # Log details
    log_type = models.CharField(
        max_length=20,
        choices=LogType.choices
    )
    
    # Timing
    scheduled_time = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When the dose was supposed to be taken"
    )
    actual_time = models.DateTimeField(
        default=timezone.now,
        help_text="When the dose was actually taken or logged"
    )
    
    # Notes and details
    notes = EncryptedTextField(
        blank=True,
        help_text="Additional notes about this log entry"
    )
    
    # Side effect details (only for side_effect log type)
    side_effect_description = EncryptedTextField(
        blank=True,
        help_text="Description of the side effect"
    )
    side_effect_severity = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Severity of side effect (1-10)"
    )
    side_effect_duration = models.CharField(
        max_length=100,
        blank=True,
        help_text="Duration of side effect (e.g., '2 hours', '1 day')"
    )
    
    # Effectiveness rating (only for effectiveness log type)
    effectiveness_rating = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="How effective the medication is (1-10)"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'medication_log'
        verbose_name = 'Medication Log'
        verbose_name_plural = 'Medication Logs'
        ordering = ['-actual_time']
        indexes = [
            models.Index(fields=['medication', 'log_type']),
            models.Index(fields=['user', 'actual_time']),
            models.Index(fields=['log_type', 'actual_time']),
        ]
    
    def __str__(self):
        return f"{self.medication.name} - {self.get_log_type_display()} - {self.actual_time.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def is_late(self):
        """Check if dose was taken late (more than 1 hour after scheduled time)."""
        if not self.scheduled_time or self.log_type != self.LogType.DOSE_TAKEN:
            return False
        
        time_diff = self.actual_time - self.scheduled_time
        return time_diff.total_seconds() > 3600  # 1 hour in seconds