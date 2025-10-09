"""
Caregiver-specific views for alerts, scheduling, and patient monitoring.

Provides comprehensive caregiver functionality including real-time alerts,
care scheduling with provider coordination, and patient status tracking.
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
import json
from datetime import datetime, timedelta

from .models import User, CaregiverLink, PatientPrivacySettings
from .caregiver_models import CaregiverAlert, CareAppointment, AppointmentParticipant, PatientStatusSnapshot
from journaling.models import JournalEntry, SymptomEntry, MedicationLog, Medication


@login_required
def caregiver_alerts_list(request):
    """
    Display all alerts for the caregiver with filtering options.
    """
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')
    
    # Get filter parameters
    severity_filter = request.GET.get('severity', '')
    patient_filter = request.GET.get('patient', '')
    unread_only = request.GET.get('unread', '') == 'true'
    alert_type_filter = request.GET.get('type', '')
    
    # Base queryset
    alerts = CaregiverAlert.objects.filter(caregiver=request.user).order_by('-created_at')
    
    # Apply filters
    if severity_filter:
        alerts = alerts.filter(severity=severity_filter)
    
    if patient_filter:
        alerts = alerts.filter(patient_id=patient_filter)
    
    if unread_only:
        alerts = alerts.filter(is_read=False)
    
    if alert_type_filter:
        alerts = alerts.filter(alert_type=alert_type_filter)
    
    # Pagination
    paginator = Paginator(alerts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get linked patients for filter dropdown
    linked_patients = User.objects.filter(
        caregiver_links_as_patient__caregiver=request.user,
        caregiver_links_as_patient__status='active'
    ).distinct()
    
    # Get alert statistics
    total_alerts = CaregiverAlert.objects.filter(caregiver=request.user).count()
    unread_count = CaregiverAlert.objects.filter(caregiver=request.user, is_read=False).count()
    urgent_count = CaregiverAlert.objects.filter(
        caregiver=request.user, 
        severity__in=['urgent', 'emergency'],
        is_read=False
    ).count()
    
    context = {
        'page_obj': page_obj,
        'linked_patients': linked_patients,
        'severity_choices': CaregiverAlert.SeverityLevel.choices,
        'alert_type_choices': CaregiverAlert.AlertType.choices,
        'total_alerts': total_alerts,
        'unread_count': unread_count,
        'urgent_count': urgent_count,
        'filters': {
            'severity': severity_filter,
            'patient': patient_filter,
            'unread': unread_only,
            'type': alert_type_filter,
        }
    }
    
    return render(request, 'roles/caregiver/alerts.html', context)


@login_required
def caregiver_alerts_unread_count(request):
    """
    API endpoint to get unread alert count for badge counter.
    """
    if request.user.role != 'caregiver':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    unread_count = CaregiverAlert.objects.filter(
        caregiver=request.user,
        is_read=False
    ).count()
    
    urgent_count = CaregiverAlert.objects.filter(
        caregiver=request.user,
        severity__in=['urgent', 'emergency'],
        is_read=False
    ).count()
    
    return JsonResponse({
        'unread_count': unread_count,
        'urgent_count': urgent_count
    })


@login_required
@require_http_methods(["POST"])
def caregiver_alert_mark_read(request, alert_id):
    """
    Mark a specific alert as read.
    """
    if request.user.role != 'caregiver':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        alert = get_object_or_404(CaregiverAlert, id=alert_id, caregiver=request.user)
        alert.mark_read()
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def caregiver_alert_mark_all_read(request):
    """
    Mark all alerts as read for the caregiver.
    """
    if request.user.role != 'caregiver':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        updated_count = CaregiverAlert.objects.filter(
            caregiver=request.user,
            is_read=False
        ).update(
            is_read=True,
            read_at=timezone.now()
        )
        
        return JsonResponse({
            'success': True,
            'updated_count': updated_count
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def caregiver_schedule_list(request):
    """
    Display calendar view of all appointments for the caregiver.
    """
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')
    
    # Get date range for calendar
    today = timezone.now().date()
    month = request.GET.get('month', today.month)
    year = request.GET.get('year', today.year)
    
    try:
        month = int(month)
        year = int(year)
    except (ValueError, TypeError):
        month = today.month
        year = today.year
    
    # Get appointments for the month
    start_date = datetime(year, month, 1).date()
    if month == 12:
        end_date = datetime(year + 1, 1, 1).date()
    else:
        end_date = datetime(year, month + 1, 1).date()
    
    appointments = CareAppointment.objects.filter(
        caregiver=request.user,
        start_time__date__gte=start_date,
        start_time__date__lt=end_date
    ).order_by('start_time')
    
    # Get linked patients for filter
    linked_patients = User.objects.filter(
        caregiver_links_as_patient__caregiver=request.user,
        caregiver_links_as_patient__status='active'
    ).distinct()
    
    context = {
        'appointments': appointments,
        'linked_patients': linked_patients,
        'current_month': month,
        'current_year': year,
        'today': today,
    }
    
    return render(request, 'roles/caregiver/schedule.html', context)


@login_required
def caregiver_schedule_create(request):
    """
    Create a new appointment with provider coordination.
    """
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')
    
    if request.method == 'POST':
        try:
            # Get form data
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            appointment_type = request.POST.get('appointment_type', 'medical')
            patient_id = request.POST.get('patient')
            start_time_str = request.POST.get('start_time')
            end_time_str = request.POST.get('end_time')
            location = request.POST.get('location', '').strip()
            is_virtual = request.POST.get('is_virtual') == 'on'
            meeting_link = request.POST.get('meeting_link', '').strip()
            notes = request.POST.get('notes', '').strip()
            preparation_notes = request.POST.get('preparation_notes', '').strip()
            participant_ids = request.POST.getlist('participants')
            
            # Validate required fields
            if not all([title, patient_id, start_time_str, end_time_str]):
                messages.error(request, 'Please fill in all required fields.')
                return redirect('caregiver_schedule_create')
            
            # Parse datetime strings
            start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
            end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
            
            # Validate patient relationship
            patient = get_object_or_404(
                User,
                id=patient_id,
                caregiver_links_as_patient__caregiver=request.user,
                caregiver_links_as_patient__status='active'
            )
            
            # Create appointment
            appointment = CareAppointment.objects.create(
                title=title,
                description=description,
                appointment_type=appointment_type,
                start_time=start_time,
                end_time=end_time,
                location=location,
                is_virtual=is_virtual,
                meeting_link=meeting_link,
                notes=notes,
                preparation_notes=preparation_notes,
                created_by=request.user,
                patient=patient,
                caregiver=request.user,
                reminder_times=[24, 2, 0.5]  # 24 hours, 2 hours, 30 minutes before
            )
            
            # Add participants
            for participant_id in participant_ids:
                if participant_id:
                    participant = User.objects.get(id=participant_id)
                    AppointmentParticipant.objects.create(
                        appointment=appointment,
                        participant=participant
                    )
            
            messages.success(request, f'Appointment "{title}" created successfully.')
            return redirect('caregiver_schedule_detail', appointment_id=appointment.id)
            
        except Exception as e:
            messages.error(request, f'Error creating appointment: {str(e)}')
    
    # Get linked patients and potential participants
    linked_patients = User.objects.filter(
        caregiver_links_as_patient__caregiver=request.user,
        caregiver_links_as_patient__status='active'
    ).distinct()
    
    clinicians = User.objects.filter(role='clinician')
    
    context = {
        'linked_patients': linked_patients,
        'clinicians': clinicians,
        'appointment_types': CareAppointment.AppointmentType.choices,
    }
    
    return render(request, 'roles/caregiver/schedule_form.html', context)


@login_required
def caregiver_schedule_detail(request, appointment_id):
    """
    View and edit appointment details.
    """
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')
    
    appointment = get_object_or_404(
        CareAppointment,
        id=appointment_id,
        caregiver=request.user
    )
    
    # Get participants
    participants = AppointmentParticipant.objects.filter(appointment=appointment)
    
    context = {
        'appointment': appointment,
        'participants': participants,
    }
    
    return render(request, 'roles/caregiver/schedule_detail.html', context)


@login_required
@require_http_methods(["POST"])
def caregiver_schedule_confirm(request, appointment_id):
    """
    Confirm appointment attendance.
    """
    if request.user.role != 'caregiver':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        appointment = get_object_or_404(
            CareAppointment,
            id=appointment_id,
            caregiver=request.user
        )
        
        appointment.confirm_participant(request.user)
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def caregiver_schedule_cancel(request, appointment_id):
    """
    Cancel appointment.
    """
    if request.user.role != 'caregiver':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        appointment = get_object_or_404(
            CareAppointment,
            id=appointment_id,
            caregiver=request.user
        )
        
        reason = request.POST.get('reason', '')
        appointment.cancel(reason)
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def caregiver_schedule_api_events(request):
    """
    JSON API endpoint for calendar events.
    """
    if request.user.role != 'caregiver':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    # Get date range
    start = request.GET.get('start')
    end = request.GET.get('end')
    
    if not start or not end:
        return JsonResponse({'error': 'Start and end dates required'}, status=400)
    
    try:
        start_date = datetime.fromisoformat(start.replace('Z', '+00:00'))
        end_date = datetime.fromisoformat(end.replace('Z', '+00:00'))
    except ValueError:
        return JsonResponse({'error': 'Invalid date format'}, status=400)
    
    # Get appointments in date range
    appointments = CareAppointment.objects.filter(
        caregiver=request.user,
        start_time__gte=start_date,
        start_time__lt=end_date
    )
    
    # Format events for calendar
    events = []
    for appointment in appointments:
        events.append({
            'id': str(appointment.id),
            'title': appointment.title,
            'start': appointment.start_time.isoformat(),
            'end': appointment.end_time.isoformat(),
            'allDay': False,
            'backgroundColor': _get_appointment_color(appointment),
            'borderColor': _get_appointment_color(appointment),
            'textColor': '#ffffff',
            'extendedProps': {
                'appointment_type': appointment.appointment_type,
                'status': appointment.status,
                'location': appointment.location,
                'patient': appointment.patient.username,
            }
        })
    
    return JsonResponse(events, safe=False)


def _get_appointment_color(appointment):
    """Get color for appointment based on type and status."""
    if appointment.status == 'cancelled':
        return '#6B7280'  # Gray
    elif appointment.status == 'completed':
        return '#10B981'  # Green
    elif appointment.appointment_type == 'emergency':
        return '#DC2626'  # Red
    elif appointment.appointment_type == 'medical':
        return '#3B82F6'  # Blue
    elif appointment.appointment_type == 'therapy':
        return '#8B5CF6'  # Purple
    else:
        return '#F97316'  # Orange


@login_required
def caregiver_patients_list(request):
    """
    List all patients with their current status.
    """
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')
    
    # Get linked patients
    linked_patients = User.objects.filter(
        caregiver_links_as_patient__caregiver=request.user,
        caregiver_links_as_patient__status='active'
    ).distinct()
    
    # Get status for each patient
    patient_statuses = []
    for patient in linked_patients:
        # Get latest status snapshot or create basic info
        latest_snapshot = PatientStatusSnapshot.objects.filter(
            patient=patient,
            caregiver=request.user
        ).order_by('-snapshot_date').first()
        
        # Get recent alerts
        recent_alerts = CaregiverAlert.objects.filter(
            caregiver=request.user,
            patient=patient,
            is_read=False
        ).order_by('-created_at')[:3]
        
        # Get latest journal entry (if permitted)
        latest_journal = None
        link = CaregiverLink.objects.filter(
            caregiver=request.user,
            patient=patient,
            status='active'
        ).first()
        
        if link and link.can_view_journals:
            latest_journal = JournalEntry.objects.filter(
                user=patient
            ).order_by('-created_at').first()
        
        patient_statuses.append({
            'patient': patient,
            'snapshot': latest_snapshot,
            'recent_alerts': recent_alerts,
            'latest_journal': latest_journal,
            'link': link,
        })
    
    context = {
        'patient_statuses': patient_statuses,
    }
    
    return render(request, 'roles/caregiver/patients_list.html', context)


@login_required
def caregiver_patient_status(request, patient_id):
    """
    Detailed patient health status dashboard.
    """
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')
    
    # Verify patient relationship
    patient = get_object_or_404(
        User,
        id=patient_id,
        caregiver_links_as_patient__caregiver=request.user,
        caregiver_links_as_patient__status='active'
    )
    
    link = CaregiverLink.objects.get(
        caregiver=request.user,
        patient=patient,
        status='active'
    )
    
    # Get date range (last 7 days)
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=7)
    
    # Get patient privacy settings
    try:
        privacy_settings = PatientPrivacySettings.objects.get(patient=patient)
        effective_permissions = privacy_settings.get_effective_permissions('caregiver')
    except PatientPrivacySettings.DoesNotExist:
        # Default permissions if no privacy settings exist
        effective_permissions = {
            'can_view_journals': True,
            'can_view_symptoms': True,
            'can_view_medications': True,
            'can_view_mood_energy': True,
            'can_view_ai_chats': False,
            'can_view_appointments': True,
            'can_receive_alerts': True,
        }
    
    # Get health data based on privacy settings (limit to last 7 days for performance)
    journal_entries = []
    symptom_entries = []
    medication_logs = []
    
    if link.can_view_journals and effective_permissions.get('can_view_journals', True):
        journal_entries = JournalEntry.objects.filter(
            user=patient,
            created_at__date__gte=start_date
        ).order_by('-created_at')[:50]  # Limit to 50 most recent entries
    
    if effective_permissions.get('can_view_symptoms', True):
        symptom_entries = SymptomEntry.objects.filter(
            user=patient,
            created_at__date__gte=start_date
        ).order_by('-created_at')[:50]  # Limit to 50 most recent entries
    
    # Get medication data based on privacy settings
    medications = []
    medication_logs = []
    
    if effective_permissions.get('can_view_medications', True):
        medications = Medication.objects.filter(user=patient, is_active=True)
        medication_logs = MedicationLog.objects.filter(
            user=patient,
            actual_time__date__gte=start_date
        ).order_by('-actual_time')[:100]  # Limit to 100 most recent logs
    
    # Calculate medication adherence
    total_scheduled_doses = 0
    taken_doses = 0
    
    for medication in medications:
        for time_str in medication.times:
            for day in range(7):
                check_date = start_date + timedelta(days=day)
                if medication.is_current and check_date >= medication.start_date:
                    if not medication.end_date or check_date <= medication.end_date:
                        total_scheduled_doses += 1
                        
                        # Check if dose was taken
                        hour, minute = map(int, time_str.split(':'))
                        scheduled_time = timezone.make_aware(
                            datetime.combine(check_date, datetime.min.time().replace(hour=hour, minute=minute))
                        )
                        
                        if MedicationLog.objects.filter(
                            medication=medication,
                            log_type='dose_taken',
                            actual_time__date=check_date,
                            actual_time__hour=hour
                        ).exists():
                            taken_doses += 1
    
    adherence_rate = (taken_doses / total_scheduled_doses) if total_scheduled_doses > 0 else 0
    
    # Get recent alerts for this patient
    recent_alerts = CaregiverAlert.objects.filter(
        caregiver=request.user,
        patient=patient
    ).order_by('-created_at')[:10]
    
    # Calculate health trends
    mood_trend = []
    energy_trend = []
    symptom_trend = []
    
    for entry in journal_entries:
        if entry.mood_level:
            mood_trend.append({
                'date': entry.created_at.date().isoformat(),
                'value': int(entry.mood_level)
            })
        if entry.energy_level:
            energy_trend.append({
                'date': entry.created_at.date().isoformat(),
                'value': int(entry.energy_level)
            })
    
    for entry in symptom_entries:
        symptom_trend.append({
            'date': entry.created_at.date().isoformat(),
            'value': entry.overall_severity
        })
    
    # Ensure trend data is properly formatted
    import json
    mood_trend_json = json.dumps(mood_trend)
    energy_trend_json = json.dumps(energy_trend)
    symptom_trend_json = json.dumps(symptom_trend)
    
    context = {
        'patient': patient,
        'link': link,
        'journal_entries': journal_entries[:5],  # Last 5 entries
        'symptom_entries': symptom_entries[:5],  # Last 5 entries
        'medications': medications,
        'medication_logs': medication_logs[:10],  # Last 10 logs
        'adherence_rate': adherence_rate,
        'recent_alerts': recent_alerts,
        'mood_trend': mood_trend,
        'energy_trend': energy_trend,
        'symptom_trend': symptom_trend,
        'mood_trend_json': mood_trend_json,
        'energy_trend_json': energy_trend_json,
        'symptom_trend_json': symptom_trend_json,
        'effective_permissions': effective_permissions,
        'privacy_settings': privacy_settings if 'privacy_settings' in locals() else None,
        'date_range': {
            'start': start_date,
            'end': end_date
        }
    }
    
    return render(request, 'roles/caregiver/patient_status.html', context)
