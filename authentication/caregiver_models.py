"""
Caregiver-specific models for alerts, appointments, and patient monitoring.

Implements comprehensive caregiver functionality including real-time alerts,
care scheduling with provider coordination, and patient status tracking.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from data_security.models import EncryptedTextField, EncryptedCharField
import uuid
from datetime import datetime, timedelta


class CaregiverAlert(models.Model):
    """
    Alert system for caregivers to monitor patient health events.
    Auto-generated based on patient activity and health data.
    """
    
    class AlertType(models.TextChoices):
        SYMPTOM_SEVERE = 'symptom_severe', 'Severe Symptoms'
        MOOD_LOW = 'mood_low', 'Low Mood'
        MEDICATION_MISSED = 'medication_missed', 'Medication Missed'
        JOURNAL_ENTRY = 'journal_entry', 'New Journal Entry'
        APPOINTMENT_REMINDER = 'appointment_reminder', 'Appointment Reminder'
        MESSAGE_RECEIVED = 'message_received', 'New Message'
        KEYWORD_ALERT = 'keyword_alert', 'Concerning Keywords'
        EMERGENCY = 'emergency', 'Emergency Alert'
    
    class SeverityLevel(models.TextChoices):
        INFO = 'info', 'Info'
        WARNING = 'warning', 'Warning'
        URGENT = 'urgent', 'Urgent'
        EMERGENCY = 'emergency', 'Emergency'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Alert details
    alert_type = models.CharField(
        max_length=20,
        choices=AlertType.choices,
        help_text="Type of alert generated"
    )
    severity = models.CharField(
        max_length=10,
        choices=SeverityLevel.choices,
        default=SeverityLevel.INFO,
        help_text="Alert severity level"
    )
    title = models.CharField(max_length=200, help_text="Alert title")
    message = EncryptedTextField(help_text="Detailed alert message")
    
    # Related users
    caregiver = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        related_name='caregiver_alerts',
        help_text="Caregiver receiving the alert"
    )
    patient = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        related_name='patient_alerts',
        help_text="Patient the alert is about"
    )
    
    # Related objects (optional)
    journal_entry = models.ForeignKey(
        'journaling.JournalEntry',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='caregiver_alerts'
    )
    symptom_entry = models.ForeignKey(
        'journaling.SymptomEntry',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='caregiver_alerts'
    )
    medication_log = models.ForeignKey(
        'journaling.MedicationLog',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='caregiver_alerts'
    )
    appointment = models.ForeignKey(
        'CareAppointment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='alerts'
    )
    
    # Alert status
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(blank=True, null=True)
    acknowledged = models.BooleanField(default=False)
    acknowledged_at = models.DateTimeField(blank=True, null=True)
    
    # Additional data
    metadata = models.JSONField(
        blank=True,
        null=True,
        help_text="Additional alert data (e.g., severity scores, keywords)"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'caregiver_alert'
        verbose_name = 'Caregiver Alert'
        verbose_name_plural = 'Caregiver Alerts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['caregiver', 'is_read', 'created_at']),
            models.Index(fields=['patient', 'created_at']),
            models.Index(fields=['alert_type', 'severity']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.get_alert_type_display()} - {self.patient.username} ({self.get_severity_display()})"
    
    def mark_read(self):
        """Mark alert as read."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    def acknowledge(self):
        """Acknowledge alert (caregiver has seen and acted on it)."""
        if not self.acknowledged:
            self.acknowledged = True
            self.acknowledged_at = timezone.now()
            self.save(update_fields=['acknowledged', 'acknowledged_at'])


class CareAppointment(models.Model):
    """
    Care appointments and scheduling system with provider coordination.
    Supports multi-participant appointments with confirmation tracking.
    """
    
    class AppointmentType(models.TextChoices):
        MEDICAL = 'medical', 'Medical Appointment'
        THERAPY = 'therapy', 'Therapy Session'
        CONSULTATION = 'consultation', 'Consultation'
        CHECKUP = 'checkup', 'Regular Checkup'
        EMERGENCY = 'emergency', 'Emergency Visit'
        HOME_CARE = 'home_care', 'Home Care Visit'
        TRANSPORT = 'transport', 'Transportation'
        OTHER = 'other', 'Other'
    
    class AppointmentStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        CONFIRMED = 'confirmed', 'Confirmed'
        CANCELLED = 'cancelled', 'Cancelled'
        COMPLETED = 'completed', 'Completed'
        RESCHEDULED = 'rescheduled', 'Rescheduled'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Appointment details
    title = models.CharField(max_length=200, help_text="Appointment title")
    description = EncryptedTextField(
        blank=True,
        help_text="Detailed appointment description"
    )
    appointment_type = models.CharField(
        max_length=20,
        choices=AppointmentType.choices,
        default=AppointmentType.MEDICAL
    )
    
    # Scheduling
    start_time = models.DateTimeField(help_text="Appointment start time")
    end_time = models.DateTimeField(help_text="Appointment end time")
    timezone = models.CharField(
        max_length=50,
        default='UTC',
        help_text="Timezone for the appointment"
    )
    
    # Location
    location = models.CharField(
        max_length=300,
        blank=True,
        help_text="Appointment location or address"
    )
    is_virtual = models.BooleanField(
        default=False,
        help_text="Whether this is a virtual appointment"
    )
    meeting_link = EncryptedTextField(
        blank=True,
        help_text="Virtual meeting link (if applicable)"
    )
    
    # Status and confirmations
    status = models.CharField(
        max_length=15,
        choices=AppointmentStatus.choices,
        default=AppointmentStatus.PENDING
    )
    patient_confirmed = models.BooleanField(default=False)
    caregiver_confirmed = models.BooleanField(default=False)
    
    # Reminders
    reminder_times = models.JSONField(
        default=list,
        help_text="Times to send reminders (e.g., [24, 2, 0.5] hours before)"
    )
    last_reminder_sent = models.DateTimeField(blank=True, null=True)
    
    # Notes and attachments
    notes = EncryptedTextField(
        blank=True,
        help_text="Additional appointment notes"
    )
    preparation_notes = EncryptedTextField(
        blank=True,
        help_text="Preparation instructions for patient"
    )
    
    # Related users
    created_by = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        related_name='created_appointments',
        help_text="User who created the appointment"
    )
    patient = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        related_name='patient_appointments',
        help_text="Patient for this appointment"
    )
    caregiver = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        related_name='caregiver_appointments',
        help_text="Primary caregiver for this appointment"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'care_appointment'
        verbose_name = 'Care Appointment'
        verbose_name_plural = 'Care Appointments'
        ordering = ['start_time']
        indexes = [
            models.Index(fields=['patient', 'start_time']),
            models.Index(fields=['caregiver', 'start_time']),
            models.Index(fields=['status', 'start_time']),
            models.Index(fields=['start_time', 'end_time']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.patient.username} ({self.start_time.strftime('%Y-%m-%d %H:%M')})"
    
    @property
    def duration(self):
        """Calculate appointment duration in minutes."""
        if self.end_time and self.start_time:
            return int((self.end_time - self.start_time).total_seconds() / 60)
        return 0
    
    @property
    def is_upcoming(self):
        """Check if appointment is in the future."""
        return self.start_time > timezone.now()
    
    @property
    def is_today(self):
        """Check if appointment is today."""
        today = timezone.now().date()
        return self.start_time.date() == today
    
    def confirm_participant(self, user):
        """Confirm appointment for a specific participant."""
        if user == self.patient:
            self.patient_confirmed = True
        elif user == self.caregiver:
            self.caregiver_confirmed = True
        
        # Update status if all required participants confirmed
        if self.patient_confirmed and self.caregiver_confirmed:
            self.status = self.AppointmentStatus.CONFIRMED
        
        self.save()
    
    def cancel(self, reason=None):
        """Cancel the appointment."""
        self.status = self.AppointmentStatus.CANCELLED
        self.cancelled_at = timezone.now()
        if reason:
            self.notes = f"{self.notes}\n\nCancellation reason: {reason}" if self.notes else f"Cancellation reason: {reason}"
        self.save()


class AppointmentParticipant(models.Model):
    """
    Links appointments to additional participants (clinicians, other caregivers).
    Tracks individual confirmation status for each participant.
    """
    
    class RSVPStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        DECLINED = 'declined', 'Declined'
        TENTATIVE = 'tentative', 'Tentative'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Related objects
    appointment = models.ForeignKey(
        CareAppointment,
        on_delete=models.CASCADE,
        related_name='participants'
    )
    participant = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        related_name='appointment_participations'
    )
    
    # RSVP details
    rsvp_status = models.CharField(
        max_length=10,
        choices=RSVPStatus.choices,
        default=RSVPStatus.PENDING
    )
    rsvp_at = models.DateTimeField(blank=True, null=True)
    rsvp_notes = EncryptedTextField(
        blank=True,
        help_text="Notes from participant about their RSVP"
    )
    
    # Invitation details
    invited_at = models.DateTimeField(auto_now_add=True)
    last_reminder_sent = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'appointment_participant'
        verbose_name = 'Appointment Participant'
        verbose_name_plural = 'Appointment Participants'
        unique_together = ['appointment', 'participant']
        indexes = [
            models.Index(fields=['appointment', 'rsvp_status']),
            models.Index(fields=['participant', 'rsvp_status']),
        ]
    
    def __str__(self):
        return f"{self.participant.username} - {self.appointment.title}"
    
    def rsvp(self, status, notes=None):
        """Update RSVP status for this participant."""
        self.rsvp_status = status
        self.rsvp_at = timezone.now()
        if notes:
            self.rsvp_notes = notes
        self.save()
        
        # Update appointment status based on all RSVPs
        self.appointment.save()  # This will trigger status update logic


class PatientStatusSnapshot(models.Model):
    """
    Snapshot of patient health status for caregiver monitoring.
    Updated daily or when significant changes occur.
    """
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Related users
    patient = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        related_name='status_snapshots'
    )
    caregiver = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        related_name='patient_status_snapshots'
    )
    
    # Health metrics
    mood_level = models.CharField(
        max_length=1,
        blank=True,
        null=True,
        help_text="Most recent mood level (1-5)"
    )
    energy_level = models.CharField(
        max_length=1,
        blank=True,
        null=True,
        help_text="Most recent energy level (1-5)"
    )
    overall_symptom_severity = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Overall symptom severity (1-10)"
    )
    
    # Medication adherence
    medication_adherence_rate = models.FloatField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Medication adherence rate (0.0-1.0)"
    )
    missed_doses_today = models.PositiveIntegerField(
        default=0,
        help_text="Number of missed doses today"
    )
    
    # Activity indicators
    last_journal_entry = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When patient last made a journal entry"
    )
    last_symptom_log = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When patient last logged symptoms"
    )
    last_medication_log = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When patient last logged medication"
    )
    
    # Status summary
    status_summary = EncryptedTextField(
        blank=True,
        help_text="AI-generated status summary"
    )
    concerns = models.JSONField(
        blank=True,
        null=True,
        help_text="List of current concerns or issues"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    snapshot_date = models.DateField(
        default=timezone.now,
        help_text="Date this snapshot represents"
    )
    
    class Meta:
        db_table = 'patient_status_snapshot'
        verbose_name = 'Patient Status Snapshot'
        verbose_name_plural = 'Patient Status Snapshots'
        ordering = ['-snapshot_date', '-created_at']
        unique_together = ['patient', 'caregiver', 'snapshot_date']
        indexes = [
            models.Index(fields=['caregiver', 'snapshot_date']),
            models.Index(fields=['patient', 'snapshot_date']),
        ]
    
    def __str__(self):
        return f"{self.patient.username} status - {self.snapshot_date}"
    
    @property
    def is_recent(self):
        """Check if snapshot is from today."""
        return self.snapshot_date == timezone.now().date()
    
    @property
    def overall_health_score(self):
        """Calculate overall health score (0-100)."""
        score = 50  # Base score
        
        # Mood contribution (20 points)
        if self.mood_level:
            mood_score = int(self.mood_level) * 4  # 1-5 -> 4-20
            score += mood_score
        
        # Energy contribution (20 points)
        if self.energy_level:
            energy_score = int(self.energy_level) * 4  # 1-5 -> 4-20
            score += energy_score
        
        # Symptom contribution (30 points, inverted)
        if self.overall_symptom_severity:
            symptom_score = (10 - int(self.overall_symptom_severity)) * 3  # 1-10 -> 27-0
            score += symptom_score
        
        # Medication adherence (30 points)
        if self.medication_adherence_rate is not None:
            adherence_score = self.medication_adherence_rate * 30
            score += adherence_score
        
        return min(100, max(0, score))
