"""
Alert generation service for caregiver notifications.

Automatically creates alerts based on patient health events, medication adherence,
and other care-related activities. Uses Django signals to trigger alert creation.
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db.models import Q
from datetime import datetime, timedelta
import logging

from .models import CaregiverLink
from .caregiver_models import CaregiverAlert
from journaling.models import JournalEntry, SymptomEntry, MedicationLog, Medication

User = get_user_model()
logger = logging.getLogger(__name__)

# Keywords that trigger urgent alerts
URGENT_KEYWORDS = [
    'pain', 'emergency', 'help', 'crisis', 'urgent', 'severe', 'worse',
    'can\'t', 'cannot', 'unable', 'struggling', 'difficult', 'hard',
    'fall', 'fell', 'accident', 'injury', 'bleeding', 'fever',
    'confused', 'disoriented', 'lost', 'scared', 'afraid'
]


def create_caregiver_alert(
    alert_type,
    severity,
    title,
    message,
    caregiver,
    patient,
    journal_entry=None,
    symptom_entry=None,
    medication_log=None,
    appointment=None,
    metadata=None
):
    """
    Create a caregiver alert with proper validation and consent checks.
    """
    try:
        # Verify caregiver-patient relationship and permissions
        link = CaregiverLink.objects.filter(
            caregiver=caregiver,
            patient=patient,
            status='active'
        ).first()
        
        if not link:
            logger.warning(f"No active caregiver link found for {caregiver.email} -> {patient.email}")
            return None
        
        if not link.can_receive_notifications:
            logger.info(f"Caregiver {caregiver.email} has notifications disabled for {patient.email}")
            return None
        
        # Create the alert
        alert = CaregiverAlert.objects.create(
            alert_type=alert_type,
            severity=severity,
            title=title,
            message=message,
            caregiver=caregiver,
            patient=patient,
            journal_entry=journal_entry,
            symptom_entry=symptom_entry,
            medication_log=medication_log,
            appointment=appointment,
            metadata=metadata or {}
        )
        
        logger.info(f"Created {severity} alert for {caregiver.email}: {title}")
        return alert
        
    except Exception as e:
        logger.error(f"Failed to create caregiver alert: {e}")
        return None


def check_urgent_keywords(text):
    """
    Check if text contains urgent keywords that require immediate attention.
    """
    if not text:
        return False
    
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in URGENT_KEYWORDS)


@receiver(post_save, sender=JournalEntry)
def handle_journal_entry_alert(sender, instance, created, **kwargs):
    """
    Create alerts when patients create journal entries.
    """
    if not created:
        return
    
    # Get active caregivers for this patient
    caregivers = User.objects.filter(
        caregiver_links_as_caregiver__patient=instance.user,
        caregiver_links_as_caregiver__status='active',
        caregiver_links_as_caregiver__can_receive_notifications=True
    )
    
    # Check for urgent keywords
    is_urgent = check_urgent_keywords(instance.content)
    severity = CaregiverAlert.SeverityLevel.URGENT if is_urgent else CaregiverAlert.SeverityLevel.INFO
    
    # Check mood level
    if instance.mood_level == '1':  # Very Low
        severity = CaregiverAlert.SeverityLevel.WARNING
        title = f"Low Mood Alert - {instance.user.first_name or instance.user.username}"
        message = f"{instance.user.first_name or instance.user.username} reported very low mood in their journal entry."
    elif is_urgent:
        title = f"Urgent Journal Entry - {instance.user.first_name or instance.user.username}"
        message = f"{instance.user.first_name or instance.user.username} created a journal entry with concerning keywords that may require immediate attention."
    else:
        title = f"New Journal Entry - {instance.user.first_name or instance.user.username}"
        message = f"{instance.user.first_name or instance.user.username} created a new journal entry."
    
    # Create alerts for all caregivers
    for caregiver in caregivers:
        create_caregiver_alert(
            alert_type=CaregiverAlert.AlertType.JOURNAL_ENTRY,
            severity=severity,
            title=title,
            message=message,
            caregiver=caregiver,
            patient=instance.user,
            journal_entry=instance,
            metadata={
                'mood_level': instance.mood_level,
                'energy_level': instance.energy_level,
                'has_urgent_keywords': is_urgent,
                'entry_type': instance.entry_type
            }
        )


@receiver(post_save, sender=SymptomEntry)
def handle_symptom_entry_alert(sender, instance, created, **kwargs):
    """
    Create alerts when patients log severe symptoms.
    """
    if not created:
        return
    
    # Check if symptoms are severe (overall severity > 7)
    if instance.overall_severity <= 7:
        return
    
    # Get active caregivers for this patient
    caregivers = User.objects.filter(
        caregiver_links_as_caregiver__patient=instance.user,
        caregiver_links_as_caregiver__status='active',
        caregiver_links_as_caregiver__can_receive_notifications=True
    )
    
    # Determine severity level
    if instance.overall_severity >= 9:
        severity = CaregiverAlert.SeverityLevel.EMERGENCY
    elif instance.overall_severity >= 8:
        severity = CaregiverAlert.SeverityLevel.URGENT
    else:
        severity = CaregiverAlert.SeverityLevel.WARNING
    
    title = f"Severe Symptoms - {instance.user.first_name or instance.user.username}"
    message = f"{instance.user.first_name or instance.user.username} reported severe symptoms with overall severity of {instance.overall_severity}/10."
    
    # Create alerts for all caregivers
    for caregiver in caregivers:
        create_caregiver_alert(
            alert_type=CaregiverAlert.AlertType.SYMPTOM_SEVERE,
            severity=severity,
            title=title,
            message=message,
            caregiver=caregiver,
            patient=instance.user,
            symptom_entry=instance,
            metadata={
                'overall_severity': instance.overall_severity,
                'symptoms': instance.symptoms,
                'mobility_level': instance.mobility_level,
                'cognitive_fog': instance.cognitive_fog
            }
        )


@receiver(post_save, sender=MedicationLog)
def handle_medication_log_alert(sender, instance, created, **kwargs):
    """
    Create alerts for missed medication doses.
    """
    if not created or instance.log_type != 'dose_missed':
        return
    
    # Get active caregivers for this patient
    caregivers = User.objects.filter(
        caregiver_links_as_caregiver__patient=instance.user,
        caregiver_links_as_caregiver__status='active',
        caregiver_links_as_caregiver__can_receive_notifications=True
    )
    
    title = f"Missed Medication - {instance.user.first_name or instance.user.username}"
    message = f"{instance.user.first_name or instance.user.username} missed a scheduled dose of {instance.medication.name}."
    
    # Create alerts for all caregivers
    for caregiver in caregivers:
        create_caregiver_alert(
            alert_type=CaregiverAlert.AlertType.MEDICATION_MISSED,
            severity=CaregiverAlert.SeverityLevel.WARNING,
            title=title,
            message=message,
            caregiver=caregiver,
            patient=instance.user,
            medication_log=instance,
            metadata={
                'medication_name': instance.medication.name,
                'scheduled_time': instance.scheduled_time,
                'actual_time': instance.actual_time
            }
        )


def check_missed_medications():
    """
    Check for missed medication doses and create alerts.
    This should be called by a scheduled task (e.g., Celery beat).
    """
    now = timezone.now()
    two_hours_ago = now - timedelta(hours=2)
    
    # Get all active medications
    active_medications = Medication.objects.filter(
        is_active=True,
        start_date__lte=now.date(),
        end_date__isnull=True
    ).exclude(end_date__lt=now.date())
    
    for medication in active_medications:
        # Check if any doses were scheduled in the last 2 hours
        scheduled_times = medication.times
        if not scheduled_times:
            continue
        
        # Check each scheduled time
        for time_str in scheduled_times:
            try:
                # Parse time and create datetime for today
                hour, minute = map(int, time_str.split(':'))
                scheduled_datetime = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
                
                # Only check if this time was 2+ hours ago
                if scheduled_datetime > two_hours_ago:
                    continue
                
                # Check if there's a log for this dose
                has_log = MedicationLog.objects.filter(
                    medication=medication,
                    log_type='dose_taken',
                    actual_time__date=scheduled_datetime.date(),
                    actual_time__hour=scheduled_datetime.hour
                ).exists()
                
                if not has_log:
                    # Create missed dose log
                    missed_log = MedicationLog.objects.create(
                        medication=medication,
                        user=medication.user,
                        log_type='dose_missed',
                        scheduled_time=scheduled_datetime,
                        actual_time=now,
                        notes='Automatically detected missed dose'
                    )
                    
                    # This will trigger the signal handler above
                    logger.info(f"Created missed dose log for {medication.user.email} - {medication.name}")
                    
            except (ValueError, AttributeError) as e:
                logger.warning(f"Error parsing medication time '{time_str}': {e}")
                continue


def create_appointment_reminder_alert(appointment):
    """
    Create reminder alert for upcoming appointment.
    """
    # Get active caregivers for this patient
    caregivers = User.objects.filter(
        caregiver_links_as_caregiver__patient=appointment.patient,
        caregiver_links_as_caregiver__status='active',
        caregiver_links_as_caregiver__can_receive_notifications=True
    )
    
    # Calculate time until appointment
    now = timezone.now()
    time_until = appointment.start_time - now
    
    if time_until.total_seconds() < 0:
        return  # Appointment is in the past
    
    hours_until = time_until.total_seconds() / 3600
    
    if hours_until <= 1:
        severity = CaregiverAlert.SeverityLevel.URGENT
        title = f"Appointment in 1 Hour - {appointment.patient.first_name or appointment.patient.username}"
    elif hours_until <= 24:
        severity = CaregiverAlert.SeverityLevel.WARNING
        title = f"Appointment Tomorrow - {appointment.patient.first_name or appointment.patient.username}"
    else:
        severity = CaregiverAlert.SeverityLevel.INFO
        title = f"Upcoming Appointment - {appointment.patient.first_name or appointment.patient.username}"
    
    message = f"Appointment '{appointment.title}' is scheduled for {appointment.start_time.strftime('%Y-%m-%d at %H:%M')}."
    
    # Create alerts for all caregivers
    for caregiver in caregivers:
        create_caregiver_alert(
            alert_type=CaregiverAlert.AlertType.APPOINTMENT_REMINDER,
            severity=severity,
            title=title,
            message=message,
            caregiver=caregiver,
            patient=appointment.patient,
            appointment=appointment,
            metadata={
                'appointment_id': str(appointment.id),
                'hours_until': hours_until,
                'location': appointment.location,
                'appointment_type': appointment.appointment_type
            }
        )


def check_upcoming_appointments():
    """
    Check for upcoming appointments and create reminder alerts.
    This should be called by a scheduled task.
    """
    from .caregiver_models import CareAppointment
    
    now = timezone.now()
    
    # Check appointments in the next 24 hours
    upcoming_appointments = CareAppointment.objects.filter(
        start_time__gt=now,
        start_time__lte=now + timedelta(hours=24),
        status__in=['pending', 'confirmed']
    )
    
    for appointment in upcoming_appointments:
        # Check if we already sent a reminder recently
        last_reminder = appointment.last_reminder_sent
        if last_reminder and (now - last_reminder).total_seconds() < 3600:  # 1 hour
            continue
        
        create_appointment_reminder_alert(appointment)
        
        # Update last reminder sent
        appointment.last_reminder_sent = now
        appointment.save(update_fields=['last_reminder_sent'])


def create_message_received_alert(patient, caregiver, message_content):
    """
    Create alert when patient sends a message to caregiver.
    """
    # Check for urgent keywords in message
    is_urgent = check_urgent_keywords(message_content)
    severity = CaregiverAlert.SeverityLevel.URGENT if is_urgent else CaregiverAlert.SeverityLevel.INFO
    
    title = f"New Message - {patient.first_name or patient.username}"
    message = f"You received a new message from {patient.first_name or patient.username}."
    
    if is_urgent:
        message += " The message contains concerning keywords that may require immediate attention."
    
    create_caregiver_alert(
        alert_type=CaregiverAlert.AlertType.MESSAGE_RECEIVED,
        severity=severity,
        title=title,
        message=message,
        caregiver=caregiver,
        patient=patient,
        metadata={
            'has_urgent_keywords': is_urgent,
            'message_preview': message_content[:100] + '...' if len(message_content) > 100 else message_content
        }
    )
