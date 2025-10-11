"""
Main views for MS Companion application.
"""

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout, authenticate, login
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db.models import Q, Avg, Count
from django.db import transaction, IntegrityError
from django.db import models
from authentication.models import Profile, Consent, CaregiverLink, ClinicianLink
import json

# Import caregiver views
from authentication.caregiver_views import *


def generate_patient_insights(user):
    """
    Generate AI-powered insights for patient dashboard based on their data.
    """
    try:
        from journaling.models import JournalEntry, SymptomEntry, Medication
        from ai_companion.services.llm_service import LLMService
        from datetime import datetime, timedelta
        
        # Get recent data (last 30 days)
        thirty_days_ago = timezone.now() - timedelta(days=30)
        
        # Get recent journal entries
        recent_journals = JournalEntry.objects.filter(
            user=user,
            created_at__gte=thirty_days_ago
        ).order_by('-created_at')[:10]
        
        # Get recent symptom entries
        recent_symptoms = SymptomEntry.objects.filter(
            user=user,
            created_at__gte=thirty_days_ago
        ).order_by('-created_at')[:20]
        
        # Get recent medication logs
        recent_medications = Medication.objects.filter(
            user=user,
            created_at__gte=thirty_days_ago
        ).order_by('-created_at')[:10]
        
        # Calculate some basic stats
        journal_count = recent_journals.count()
        symptom_count = recent_symptoms.count()
        
        # Calculate average mood (convert CharField to int for averaging)
        mood_entries = recent_journals.filter(mood_level__isnull=False).exclude(mood_level='')
        if mood_entries.exists():
            mood_values = [int(entry.mood_level) for entry in mood_entries if entry.mood_level.isdigit()]
            avg_mood = sum(mood_values) / len(mood_values) if mood_values else 5
        else:
            avg_mood = 5
        
        # Most common symptoms
        common_symptoms = recent_symptoms.values('symptom_type').annotate(
            count=models.Count('symptom_type')
        ).order_by('-count')[:3]
        
        # Build data summary for AI
        data_summary = f"""
        Patient Data Summary (Last 30 days):
        - Journal entries: {journal_count}
        - Symptom logs: {symptom_count}
        - Average mood: {avg_mood:.1f}/10
        - Most common symptoms: {', '.join([s['symptom_type'] for s in common_symptoms])}
        - Recent journal themes: {', '.join([j.content[:50] + '...' for j in recent_journals[:3]])}
        """
        
        # Generate AI insights
        llm_service = LLMService()
        
        messages = [
            {
                'role': 'user',
                'content': f"""Based on this patient data, provide a brief, encouraging insight for their dashboard (max 2 sentences):

{data_summary}

Focus on:
- Positive patterns you notice
- Encouragement for their MS journey
- Any concerning trends that need attention
- Personalized advice based on their data

Keep it warm, supportive, and specific to their actual data."""
            }
        ]
        
        response = llm_service.generate_response(messages, temperature=0.7)
        return response.content if response else "Keep up the great work with your health tracking! Your consistency is making a difference in managing your MS journey."
        
    except Exception as e:
        # Fallback insight if AI fails
        return "Keep up the great work with your health tracking! Your consistency is making a difference in managing your MS journey."

User = get_user_model()


def health_check(request):
    """Health check endpoint for production monitoring."""
    return JsonResponse({
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'version': '1.0.0'
    })


def home(request):
    """Home page view with role-based redirection."""
    if request.user.is_authenticated:
        # Redirect authenticated users to their role-specific dashboard
        if request.user.role == 'patient':
            return redirect('patient_dashboard')
        elif request.user.role == 'caregiver':
            return redirect('caregiver_dashboard')
        elif request.user.role == 'clinician':
            return redirect('clinician_dashboard')
        elif request.user.role == 'admin':
            return redirect('admin_dashboard')
    
    # Show landing page for unauthenticated users
    context = {
        'is_authenticated': False
    }
    return render(request, 'landing.html', context)


@login_required
def profile(request):
    """User profile view."""
    # Get or create user profile
    try:
        profile = request.user.profile
    except:
        # Create profile if it doesn't exist
        from authentication.models import Profile
        profile = Profile.objects.create(
            user=request.user,
            first_name=request.user.first_name or '',
            last_name=request.user.last_name or '',
            ms_type='rrms',  # Default to RRMS
            language='en',
            daily_goals='[]'  # JSON string, not list
        )
    
    return render(request, 'authentication/profile.html', {
        'profile': profile
    })


@login_required
def consents(request):
    """User consents view."""
    from authentication.models import Consent
    consents = Consent.objects.filter(user=request.user)
    return render(request, 'authentication/consents.html', {
        'consents': consents
    })


def login_view(request):
    """Login page view."""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if username and password:
            user = authenticate(request, username=username, password=password)
            if user is not None:
                if user.is_active:
                    login(request, user)
                    messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                    return redirect('home')
                else:
                    messages.error(request, 'Your account is disabled.')
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Please fill in all fields.')
    
    return render(request, 'authentication/login.html')


def register_view(request):
    """Register page view."""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        role = request.POST.get('role', 'patient')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        
        # Validation
        if not all([username, email, password1, password2]):
            messages.error(request, 'Please fill in all required fields.')
        elif password1 != password2:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
        else:
            try:
                # Create user
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password1,
                    role=role,
                    first_name=first_name,
                    last_name=last_name
                )
                
                # Create profile
                Profile.objects.create(
                    user=user,
                    language='en',
                    timezone='UTC',
                    notification_preferences={
                        'email': True,
                        'push': True,
                        'sms': False
                    }
                )
                
                # Create consent
                Consent.objects.create(
                    user=user,
                    consent_type='data_processing',
                    version='1.0',
                    consent_text='I consent to the processing of my personal data for MS Companion services.',
                    consent_summary='Data processing consent',
                    status='granted',
                    granted_at=timezone.now()
                )
                
                messages.success(request, 'Account created successfully! Please log in.')
                return redirect('login')
                
            except Exception as e:
                messages.error(request, f'Error creating account: {str(e)}')
    
    return render(request, 'authentication/register.html')


def custom_logout(request):
    """Custom logout view."""
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('home')


# Role-specific dashboard views
@login_required
def patient_dashboard(request):
    """Patient-specific dashboard."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This area is for patients only.')
        return redirect('home')
    
    # Get patient-specific data
    from journaling.models import JournalEntry
    from ai_companion.models import ChatMessage
    
    # Recent journal entries
    recent_entries = JournalEntry.objects.filter(user=request.user).order_by('-created_at')[:5]
    
    # Today's mood and symptoms
    today_entry = JournalEntry.objects.filter(
        user=request.user,
        entry_date=timezone.now().date()
    ).first()
    
    # Journal streak calculation
    journal_streak = 0
    current_date = timezone.now().date()
    while JournalEntry.objects.filter(
        user=request.user,
        entry_date=current_date
    ).exists():
        journal_streak += 1
        current_date -= timezone.timedelta(days=1)
    
    # AI chat count
    ai_chat_count = ChatMessage.objects.filter(
        session__user=request.user,
        message_type='ai'
    ).count()
    
    # Generate AI insights based on user data
    ai_insights = generate_patient_insights(request.user)
    
    context = {
        'user': request.user,
        'recent_entries': recent_entries,
        'today_mood': today_entry.mood_level if today_entry else None,
        'today_mood_text': today_entry.get_mood_level_display() if today_entry and today_entry.mood_level else 'Neutral',
        'symptom_level': 'medium',  # Placeholder
        'symptom_level_text': 'Medium',
        'journal_streak': journal_streak,
        'ai_chat_count': ai_chat_count,
        'ai_insights': ai_insights,
    }
    
    return render(request, 'roles/patient/dashboard.html', context)


@login_required
def caregiver_dashboard(request):
    """Caregiver-specific dashboard."""
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')
    
    # Get caregiver-specific data
    from authentication.models import CaregiverLink
    from authentication.caregiver_models import CaregiverAlert, CareAppointment
    from journaling.models import JournalEntry, SymptomEntry, MedicationLog
    from django.utils import timezone
    from datetime import timedelta
    
    # Get linked patients with alert counts
    linked_patients = CaregiverLink.objects.filter(caregiver=request.user, status='active')
    patient_ids = [link.patient.id for link in linked_patients]
    
    # Add alert counts for each patient
    for link in linked_patients:
        link.unread_alerts_count = CaregiverAlert.objects.filter(
            caregiver=request.user,
            patient=link.patient,
            is_read=False
        ).count()
    
    # Get recent alerts
    recent_alerts = CaregiverAlert.objects.filter(
        caregiver=request.user,
        is_read=False
    ).order_by('-created_at')[:5]
    
    # Get upcoming appointments
    upcoming_appointments = CareAppointment.objects.filter(
        caregiver=request.user,
        start_time__gte=timezone.now(),
        status__in=['pending', 'confirmed']
    ).order_by('start_time')[:3]
    
    # Get recent patient activity
    recent_activity = []
    
    # Recent journal entries (if permitted)
    for link in linked_patients:
        if link.can_view_journals:
            journal_entries = JournalEntry.objects.filter(
                user=link.patient
            ).order_by('-created_at')[:2]
            for entry in journal_entries:
                recent_activity.append({
                    'type': 'journal',
                    'patient': link.patient,
                    'entry': entry,
                    'timestamp': entry.created_at,
                    'message': f"{link.patient.first_name or link.patient.username} created a journal entry"
                })
    
    # Recent symptom entries
    if patient_ids:
        symptom_entries = SymptomEntry.objects.filter(
            user_id__in=patient_ids
        ).order_by('-created_at')[:3]
        for entry in symptom_entries:
            patient = next((p for p in linked_patients if p.patient.id == entry.user_id), None)
            if patient:
                recent_activity.append({
                    'type': 'symptom',
                    'patient': patient.patient,
                    'entry': entry,
                    'timestamp': entry.created_at,
                    'message': f"{patient.patient.first_name or patient.patient.username} logged symptoms (severity: {entry.overall_severity}/10)"
                })
    
    # Recent medication logs
    if patient_ids:
        medication_logs = MedicationLog.objects.filter(
            user_id__in=patient_ids
        ).order_by('-actual_time')[:3]
        for log in medication_logs:
            patient = next((p for p in linked_patients if p.patient.id == log.user_id), None)
            if patient:
                recent_activity.append({
                    'type': 'medication',
                    'patient': patient.patient,
                    'entry': log,
                    'timestamp': log.actual_time,
                    'message': f"{patient.patient.first_name or patient.patient.username} {log.get_log_type_display().lower()} {log.medication.name}"
                })
    
    # Sort activity by timestamp
    recent_activity.sort(key=lambda x: x['timestamp'], reverse=True)
    recent_activity = recent_activity[:5]
    
    # Get alert counts
    unread_alert_count = CaregiverAlert.objects.filter(
        caregiver=request.user,
        is_read=False
    ).count()
    
    urgent_alert_count = CaregiverAlert.objects.filter(
        caregiver=request.user,
        severity__in=['urgent', 'emergency'],
        is_read=False
    ).count()
    
    # Get pending caregiver links
    pending_links = CaregiverLink.objects.filter(
        caregiver=request.user,
        status='pending'
    )
    
    # Add alert counts for each patient
    for link in linked_patients:
        link.patient_alert_count = CaregiverAlert.objects.filter(
            caregiver=request.user,
            patient=link.patient,
            is_read=False
        ).count()
    
    context = {
        'user': request.user,
        'linked_patients': linked_patients,
        'patient_count': linked_patients.count(),
        'pending_count': pending_links.count(),
        'recent_alerts': recent_alerts,
        'upcoming_appointments': upcoming_appointments,
        'recent_activity': recent_activity,
        'unread_alert_count': unread_alert_count,
        'urgent_alert_count': urgent_alert_count,
    }
    
    return render(request, 'roles/caregiver/dashboard.html', context)


@login_required
def clinician_dashboard(request):
    """Clinician-specific dashboard."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, User
    from journaling.models import JournalEntry, SymptomEntry, Medication
    from django.db.models import Avg, Count, Max
    from django.utils import timezone
    from datetime import timedelta
    
    # Get assigned patients through ClinicianLink
    patient_links = ClinicianLink.objects.filter(
        clinician=request.user,
        status='active',
        can_view_journals=True
    ).select_related('patient', 'patient__profile')
    
    assigned_patients = [link.patient for link in patient_links]
    
    # Get patient data with health metrics for Patient Overview
    patients_data = []
    thirty_days_ago = timezone.now() - timedelta(days=30)
    
    for link in patient_links:
        patient = link.patient
        
        # Get recent journal entries
        recent_entries = JournalEntry.objects.filter(
            user=patient,
            created_at__gte=thirty_days_ago
        ).order_by('-created_at')
        
        # Get recent symptom entries
        recent_symptoms = SymptomEntry.objects.filter(
            user=patient,
            created_at__gte=thirty_days_ago
        ).order_by('-created_at')
        
        # Get current medications
        current_medications = Medication.objects.filter(
            user=patient,
            is_active=True
        )
        
        # Calculate health metrics
        last_entry = recent_entries.first()
        last_symptom = recent_symptoms.first()
        
        # Calculate average mood and energy
        # Calculate average mood (convert CharField to int for averaging)
        mood_entries = recent_entries.filter(mood_level__isnull=False).exclude(mood_level='')
        if mood_entries.exists():
            mood_values = [int(entry.mood_level) for entry in mood_entries if entry.mood_level.isdigit()]
            avg_mood = sum(mood_values) / len(mood_values) if mood_values else 0
        else:
            avg_mood = 0
        
        # Calculate average energy (convert CharField to int for averaging)
        energy_entries = recent_entries.filter(energy_level__isnull=False).exclude(energy_level='')
        if energy_entries.exists():
            energy_values = [int(entry.energy_level) for entry in energy_entries if entry.energy_level.isdigit()]
            avg_energy = sum(energy_values) / len(energy_values) if energy_values else 0
        else:
            avg_energy = 0
        
        # Calculate medication adherence
        total_medications = current_medications.count()
        adherence_rate = 0
        if total_medications > 0:
            # Simple adherence calculation - in real app, this would be more sophisticated
            adherence_rate = 85  # Placeholder
        
        # Determine health status
        health_status = 'stable'
        if last_symptom and last_symptom.overall_severity and last_symptom.overall_severity > 7:
            health_status = 'needs_attention'
        elif avg_mood and avg_mood < 3:
            health_status = 'needs_attention'
        elif adherence_rate < 70:
            health_status = 'needs_attention'
        
        # Get most common symptom
        most_common_symptom = 'None'
        if last_symptom and last_symptom.symptoms:
            try:
                import json
                if isinstance(last_symptom.symptoms, str):
                    symptoms_dict = json.loads(last_symptom.symptoms)
                else:
                    symptoms_dict = last_symptom.symptoms
                
                if symptoms_dict:
                    # Get the symptom with highest severity
                    most_common_symptom = max(symptoms_dict.items(), key=lambda x: x[1])[0]
            except (json.JSONDecodeError, TypeError, ValueError):
                most_common_symptom = 'Unknown'
        
        patients_data.append({
            'patient': patient,
            'link': link,
            'last_entry': last_entry,
            'last_symptom': last_symptom,
            'avg_mood': round(avg_mood, 1) if avg_mood else 0,
            'avg_energy': round(avg_energy, 1) if avg_energy else 0,
            'adherence_rate': adherence_rate,
            'health_status': health_status,
            'medication_count': total_medications,
            'recent_entries_count': recent_entries.count(),
            'most_common_symptom': most_common_symptom,
        })
    
    # Recent patient activity (all patients)
    recent_entries = JournalEntry.objects.filter(
        user__in=assigned_patients
    ).order_by('-created_at')[:10]
    
    context = {
        'user': request.user,
        'assigned_patients': assigned_patients,
        'patients_data': patients_data,  # New detailed patient data
        'patient_count': len(assigned_patients),
        'recent_entries': recent_entries,
    }
    
    return render(request, 'roles/clinician/dashboard.html', context)


@login_required
def add_patient(request):
    """Show pending patient requests for clinician approval."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import User, ClinicianLink
    
    # Get pending requests from patients to this clinician
    pending_requests = ClinicianLink.objects.filter(
        clinician=request.user,
        status='pending'
    ).select_related('patient', 'patient__profile').order_by('-created_at')
    
    # Get current active patients
    current_patients = User.objects.filter(
        clinician_links_as_patient__clinician=request.user,
        clinician_links_as_patient__status='active'
    ).select_related('profile').distinct()
    
    context = {
        'user': request.user,
        'pending_requests': pending_requests,
        'current_patients': current_patients,
    }
    
    return render(request, 'roles/clinician/add_patient.html', context)


@login_required
def clinician_approve_patient(request, request_id):
    """Clinician approves a patient request."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This action is for clinicians only.')
        return redirect('home')
    
    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('clinician_add_patient')
    
    try:
        from authentication.models import ClinicianLink
        
        clinician_link = ClinicianLink.objects.get(
            id=request_id,
            clinician=request.user,
            status='pending'
        )
        
        # Approve the request
        clinician_link.status = 'active'
        clinician_link.approved_at = timezone.now()
        clinician_link.save()
        
        patient_name = clinician_link.patient.profile.first_name or clinician_link.patient.username
        messages.success(request, f'Patient request from {patient_name} has been approved.')
        
    except ClinicianLink.DoesNotExist:
        messages.error(request, 'Request not found or already processed.')
    except Exception as e:
        messages.error(request, f'An error occurred: {str(e)}')
    
    return redirect('clinician_add_patient')


@login_required
def clinician_reject_patient(request, request_id):
    """Clinician rejects a patient request."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This action is for clinicians only.')
        return redirect('home')
    
    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('clinician_add_patient')
    
    try:
        from authentication.models import ClinicianLink
        
        clinician_link = ClinicianLink.objects.get(
            id=request_id,
            clinician=request.user,
            status='pending'
        )
        
        patient_name = clinician_link.patient.profile.first_name or clinician_link.patient.username
        
        # Reject the request by deleting it
        clinician_link.delete()
        
        messages.info(request, f'Patient request from {patient_name} has been rejected.')
        
    except ClinicianLink.DoesNotExist:
        messages.error(request, 'Request not found or already processed.')
    except Exception as e:
        messages.error(request, f'An error occurred: {str(e)}')
    
    return redirect('clinician_add_patient')


@login_required
def clinician_decline_patient(request, request_id):
    """Clinician declines a patient request using link_id parameter."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This action is for clinicians only.')
        return redirect('home')
    
    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('clinician_dashboard')
    
    try:
        from authentication.models import ClinicianLink
        
        clinician_link = ClinicianLink.objects.get(
            id=request_id,
            clinician=request.user,
            status='pending'
        )
        
        patient_name = clinician_link.patient.profile.first_name or clinician_link.patient.username
        
        # Decline the request by deleting it
        clinician_link.delete()
        
        messages.info(request, f'Patient request from {patient_name} has been declined.')
        
    except ClinicianLink.DoesNotExist:
        messages.error(request, 'Request not found or already processed.')
    except Exception as e:
        messages.error(request, f'An error occurred: {str(e)}')
    
    return redirect('clinician_dashboard')


@login_required
def admin_dashboard(request):
    """Admin-specific dashboard."""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. This area is for administrators only.')
        return redirect('home')
    
    # Get admin-specific data
    from authentication.models import User
    from journaling.models import JournalEntry
    from ai_companion.models import ChatMessage
    
    # System statistics
    total_users = User.objects.count()
    patient_count = User.objects.filter(role='patient').count()
    caregiver_count = User.objects.filter(role='caregiver').count()
    clinician_count = User.objects.filter(role='clinician').count()
    
    # Recent activity
    recent_entries = JournalEntry.objects.order_by('-created_at')[:10]
    recent_chats = ChatMessage.objects.order_by('-created_at')[:10]
    
    context = {
        'user': request.user,
        'total_users': total_users,
        'patient_count': patient_count,
        'caregiver_count': caregiver_count,
        'clinician_count': clinician_count,
        'recent_entries': recent_entries,
        'recent_chats': recent_chats,
    }
    
    return render(request, 'roles/admin/dashboard.html', context)


# Caregiver: Add Patient listing and request flow
@login_required
def caregiver_add_patient(request):
    """Show pending patient requests and current active patients for caregivers."""
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')

    # Get pending requests from patients to this caregiver
    pending_requests = CaregiverLink.objects.filter(
        caregiver=request.user,
        status='pending'
    ).select_related('patient', 'patient__profile').order_by('-created_at')
    
    # Get current active patients
    current_patients = User.objects.filter(
        caregiver_links_as_patient__caregiver=request.user,
        caregiver_links_as_patient__status='active'
    ).select_related('profile').distinct()
    
    context = {
        'user': request.user,
        'pending_requests': pending_requests,
        'current_patients': current_patients,
    }

    return render(request, 'roles/caregiver/add_patient.html', context)


@login_required
def caregiver_approve_patient(request, request_id):
    """Caregiver approves a patient request."""
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')
    
    try:
        link = CaregiverLink.objects.get(
            id=request_id,
            caregiver=request.user,
            status='pending'
        )
    except CaregiverLink.DoesNotExist:
        messages.error(request, 'Request not found or already processed.')
        return redirect('caregiver_add_patient')
    
    # Approve the link
    link.status = 'active'
    link.caregiver_approved_at = timezone.now()
    link.approved_at = timezone.now()
    link.save()
    
    # Get patient name for success message
    patient_name = ""
    if link.patient.profile.first_name and link.patient.profile.last_name:
        patient_name = f"{link.patient.profile.first_name} {link.patient.profile.last_name}"
    else:
        patient_name = link.patient.username
    
    messages.success(request, f'Successfully approved {patient_name} as your patient.')
    return redirect('caregiver_add_patient')


@login_required
def caregiver_decline_patient(request, request_id):
    """Caregiver declines a patient request."""
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')
    
    try:
        link = CaregiverLink.objects.get(
            id=request_id,
            caregiver=request.user,
            status='pending'
        )
    except CaregiverLink.DoesNotExist:
        messages.error(request, 'Request not found or already processed.')
        return redirect('caregiver_add_patient')
    
    # Decline the link
    link.status = 'revoked'
    link.revoked_at = timezone.now()
    link.save()
    
    # Get patient name for success message
    patient_name = ""
    if link.patient.profile.first_name and link.patient.profile.last_name:
        patient_name = f"{link.patient.profile.first_name} {link.patient.profile.last_name}"
    else:
        patient_name = link.patient.username
    
    messages.success(request, f'Successfully declined {patient_name}\'s request.')
    return redirect('caregiver_add_patient')


@login_required
def caregiver_request_patient(request, patient_id):
    """Create or ensure a pending caregiver request to a patient."""
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This action is for caregivers only.')
        return redirect('home')

    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('caregiver_add_patient')

    try:
        # Use atomic transaction with row locking to prevent race conditions
        with transaction.atomic():
            # Lock the patient row to prevent concurrent modifications
            try:
                patient = User.objects.select_for_update().get(id=patient_id, role='patient')
            except User.DoesNotExist:
                messages.error(request, 'Patient not found.')
                return redirect('caregiver_add_patient')

            # Prevent requesting if patient already has an active caregiver link
            has_active = CaregiverLink.objects.filter(patient=patient, status='active').exists()
            if has_active:
                messages.warning(request, 'This patient already has a caregiver.')
                return redirect('caregiver_add_patient')

            # Ensure patient has consented or is pending caregiver access
            has_caregiver_consent = Consent.objects.filter(
                user=patient,
                consent_type='caregiver_access',
                status__in=['granted', 'pending']
            ).exists()

            if not has_caregiver_consent:
                messages.warning(request, 'This patient has not requested caregiver support yet.')
                return redirect('caregiver_add_patient')

            link, created = CaregiverLink.objects.get_or_create(
                patient=patient,
                caregiver=request.user,
                defaults={
                    'status': 'pending',
                    'relationship': 'caregiver',
                    'created_by': request.user,
                }
            )
    except IntegrityError:
        # Fallback: Handle race condition where another request created an active link
        messages.warning(request, 'This patient already has a caregiver or your request is being processed.')
        return redirect('caregiver_add_patient')

    if created:
        messages.success(request, 'Request sent. Awaiting patient approval.')
    else:
        if link.status == 'pending':
            messages.info(request, 'Request is already pending approval.')
        elif link.status == 'active':
            messages.info(request, 'You are already linked to this patient.')
        else:
            # Reuse the link by setting it back to pending
            link.status = 'pending'
            link.created_by = request.user
            link.approved_at = None
            link.revoked_at = None
            link.save(update_fields=['status', 'created_by', 'approved_at', 'revoked_at', 'updated_at'])
            messages.success(request, 'Request re-sent. Awaiting patient approval.')

    return redirect('caregiver_add_patient')


@login_required
def caregiver_remove_patient(request, link_id):
    """Remove/revoke a caregiver-patient link."""
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This action is for caregivers only.')
        return redirect('home')

    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('caregiver_dashboard')

    try:
        # Find the link where the current user is the caregiver
        link = CaregiverLink.objects.get(
            id=link_id, 
            caregiver=request.user, 
            status='active'
        )
    except CaregiverLink.DoesNotExist:
        messages.error(request, 'Patient link not found or already removed.')
        return redirect('caregiver_dashboard')

    # Revoke the link
    link.status = 'revoked'
    link.save(update_fields=['status', 'updated_at'])
    
    patient_name = f"{link.patient.profile.first_name} {link.patient.profile.last_name}".strip()
    if not patient_name:
        patient_name = link.patient.username
    
    messages.success(request, f'Successfully removed {patient_name} from your patient list.')
    return redirect('caregiver_dashboard')


# Patient: handle incoming caregiver requests
@login_required
def patient_caregiver_requests(request):
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This area is for patients only.')
        return redirect('home')

    pending_requests = CaregiverLink.objects.filter(patient=request.user, status='pending')

    context = {
        'user': request.user,
        'pending_requests': pending_requests,
    }
    return render(request, 'roles/patient/caregiver_requests.html', context)


@login_required
def patient_approve_caregiver(request, link_id):
    if request.user.role != 'patient':
        messages.error(request, 'Access denied.')
        return redirect('home')
    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('patient_caregiver_requests')

    try:
        link = CaregiverLink.objects.get(id=link_id, patient=request.user, status='pending')
    except CaregiverLink.DoesNotExist:
        messages.error(request, 'Request not found or already handled.')
        return redirect('patient_caregiver_requests')

    link.status = 'active'
    link.approved_at = timezone.now()
    link.save(update_fields=['status', 'approved_at', 'updated_at'])
    messages.success(request, 'Caregiver request approved.')
    return redirect('patient_caregiver_requests')


@login_required
def patient_decline_caregiver(request, link_id):
    if request.user.role != 'patient':
        messages.error(request, 'Access denied.')
        return redirect('home')
    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('patient_caregiver_requests')

    try:
        link = CaregiverLink.objects.get(id=link_id, patient=request.user, status='pending')
    except CaregiverLink.DoesNotExist:
        messages.error(request, 'Request not found or already handled.')
        return redirect('patient_caregiver_requests')

    link.status = 'revoked'
    link.revoked_at = timezone.now()
    link.save(update_fields=['status', 'revoked_at', 'updated_at'])
    messages.info(request, 'Caregiver request declined.')
    return redirect('patient_caregiver_requests')


@login_required
def patient_browse_caregivers(request):
    """Browse available caregivers with optimized link status lookup."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This area is for patients only.')
        return redirect('home')
    
    query = request.GET.get('q', '').strip()
    
    # Get all caregivers
    available_caregivers = User.objects.filter(role='caregiver')
    
    if query:
        available_caregivers = available_caregivers.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )
    
    # Create optimized lookup dictionary for caregiver links
    # This prevents O(n×m) nested loops in the template
    caregiver_links = CaregiverLink.objects.filter(patient=request.user)
    caregiver_links_dict = {link.caregiver_id: link for link in caregiver_links}
    
    context = {
        'user': request.user,
        'available_caregivers': available_caregivers,
        'caregiver_links_dict': caregiver_links_dict,
        'query': query,
    }
    
    return render(request, 'roles/patient/browse_caregivers.html', context)


@login_required
def patient_request_caregiver(request, caregiver_id):
    """Create a request to a caregiver."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This action is for patients only.')
        return redirect('home')
    
    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('patient_browse_caregivers')
    
    try:
        caregiver = User.objects.get(id=caregiver_id, role='caregiver')
    except User.DoesNotExist:
        messages.error(request, 'Caregiver not found.')
        return redirect('patient_browse_caregivers')
    
    # Check if there's already an active or pending link
    existing_link = CaregiverLink.objects.filter(
        patient=request.user, 
        caregiver=caregiver,
        status__in=['active', 'pending']
    ).first()
    
    if existing_link:
        if existing_link.status == 'active':
            messages.warning(request, 'This caregiver is already linked to your account.')
        else:
            messages.warning(request, 'You already have a pending request with this caregiver.')
        return redirect('patient_browse_caregivers')
    
    # Create or reactivate the link
    link, created = CaregiverLink.objects.get_or_create(
        patient=request.user,
        caregiver=caregiver,
        defaults={
            'status': 'pending',
            'relationship': 'caregiver',
            'created_by': request.user,
        }
    )
    
    if not created and link.status == 'revoked':
        # Reactivate revoked link
        link.status = 'pending'
        link.save(update_fields=['status', 'updated_at'])
    
    messages.success(request, f'Request sent to {caregiver.first_name} {caregiver.last_name}.')
    return redirect('patient_browse_caregivers')


@login_required
def patient_caregivers(request):
    """Patient's caregiver management dashboard."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This area is for patients only.')
        return redirect('home')
    
    # Get active caregivers
    active_caregivers = CaregiverLink.objects.filter(
        patient=request.user, 
        status='active'
    ).select_related('caregiver')
    
    # Get pending requests
    pending_requests = CaregiverLink.objects.filter(
        patient=request.user, 
        status='pending'
    ).select_related('caregiver')
    
    context = {
        'user': request.user,
        'active_caregivers': active_caregivers,
        'pending_requests': pending_requests,
    }
    
    return render(request, 'roles/patient/caregivers.html', context)


@login_required
def patient_remove_caregiver(request, link_id):
    """Remove/revoke a patient-caregiver link from patient side."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This action is for patients only.')
        return redirect('home')

    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('patient_caregivers')

    try:
        # Find the link where the current user is the patient
        link = CaregiverLink.objects.get(
            id=link_id, 
            patient=request.user, 
            status='active'
        )
    except CaregiverLink.DoesNotExist:
        messages.error(request, 'Caregiver link not found or already removed.')
        return redirect('patient_caregivers')

    # Revoke the link
    link.status = 'revoked'
    link.save(update_fields=['status', 'updated_at'])
    
    caregiver_name = f"{link.caregiver.profile.first_name} {link.caregiver.profile.last_name}".strip()
    if not caregiver_name:
        caregiver_name = link.caregiver.username
    
    messages.success(request, f'Successfully removed {caregiver_name} from your caregiver list.')
    return redirect('patient_caregivers')


@login_required
def patient_clinicians(request):
    """Patient's clinician management dashboard."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This area is for patients only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink
    
    # Get active clinician links
    active_links = ClinicianLink.objects.filter(
        patient=request.user, 
        status='active'
    ).select_related('clinician', 'clinician__profile')
    
    # Get pending clinician links
    pending_links = ClinicianLink.objects.filter(
        patient=request.user, 
        status='pending'
    ).select_related('clinician', 'clinician__profile')
    
    # For backward compatibility, also provide current_links (all links)
    current_links = ClinicianLink.objects.filter(
        patient=request.user
    ).select_related('clinician', 'clinician__profile')
    
    context = {
        'user': request.user,
        'active_links': active_links,
        'pending_links': pending_links,
        'current_links': current_links,  # For backward compatibility
    }
    
    return render(request, 'roles/patient/clinicians.html', context)


@login_required
def patient_browse_clinicians(request):
    """Browse available clinicians for patients to request."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This area is for patients only.')
        return redirect('home')
    
    query = request.GET.get('q', '').strip()
    
    # Get all clinicians with their profiles
    clinicians = User.objects.filter(role='clinician').select_related('profile')
    
    # Filter by search query if provided
    if query:
        clinicians = clinicians.filter(
            Q(profile__first_name__icontains=query) |
            Q(profile__last_name__icontains=query) |
            Q(email__icontains=query) |
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )
    
    # Get existing links to track pending and active connections
    existing_links = ClinicianLink.objects.filter(
        patient=request.user,
        status__in=['active', 'pending']
    )
    
    # Get IDs of clinicians with pending requests
    pending_clinician_ids = set(
        existing_links.filter(status='pending').values_list('clinician_id', flat=True)
    )
    
    # Get IDs of clinicians already connected
    connected_clinician_ids = set(
        existing_links.filter(status='active').values_list('clinician_id', flat=True)
    )
    
    # Show all clinicians, but mark their status appropriately
    available_clinicians = clinicians
    
    context = {
        'available_clinicians': available_clinicians,
        'pending_clinician_ids': pending_clinician_ids,
        'connected_clinician_ids': connected_clinician_ids,
        'query': query,
    }
    
    return render(request, 'roles/patient/browse_clinicians.html', context)


@login_required
def patient_request_clinician(request, clinician_id):
    """Create a request from patient to clinician."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This action is for patients only.')
        return redirect('home')

    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('patient_browse_clinicians')

    try:
        # Use atomic transaction to prevent race conditions
        with transaction.atomic():
            try:
                clinician = User.objects.select_for_update().get(id=clinician_id, role='clinician')
            except User.DoesNotExist:
                messages.error(request, 'Clinician not found.')
                return redirect('patient_browse_clinicians')

            # Check if link already exists
            existing_link = ClinicianLink.objects.filter(
                patient=request.user,
                clinician=clinician
            ).first()

            if existing_link:
                if existing_link.status == 'active':
                    messages.info(request, 'You are already connected to this clinician.')
                elif existing_link.status == 'pending':
                    messages.info(request, 'Request is already pending approval.')
                else:
                    # Reactivate revoked/expired link
                    existing_link.status = 'pending'
                    existing_link.created_by = request.user
                    existing_link.approved_at = None
                    existing_link.revoked_at = None
                    existing_link.save(update_fields=['status', 'created_by', 'approved_at', 'revoked_at', 'updated_at'])
                    messages.success(request, 'Request re-sent. Awaiting clinician approval.')
            else:
                # Create new link
                ClinicianLink.objects.create(
                    patient=request.user,
                    clinician=clinician,
                    status='pending',
                    created_by=request.user
                )
                messages.success(request, 'Request sent. Awaiting clinician approval.')

    except IntegrityError:
        messages.warning(request, 'Request is being processed.')
        return redirect('patient_browse_clinicians')

    return redirect('patient_browse_clinicians')


@login_required
def patient_clinician_requests(request):
    """View patient's pending clinician requests."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This area is for patients only.')
        return redirect('home')
    
    pending_requests = ClinicianLink.objects.filter(
        patient=request.user,
        status='pending'
    ).select_related('clinician__profile')
    
    context = {
        'pending_requests': pending_requests,
    }
    
    return render(request, 'roles/patient/clinician_requests.html', context)


@login_required
def patient_remove_clinician(request, link_id):
    """Remove/revoke a patient-clinician link from patient side."""
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This action is for patients only.')
        return redirect('home')

    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('patient_clinicians')

    try:
        from authentication.models import ClinicianLink
        
        # Find the link where the current user is the patient
        link = ClinicianLink.objects.get(
            id=link_id, 
            patient=request.user, 
            status='active'
        )
    except ClinicianLink.DoesNotExist:
        messages.error(request, 'Clinician link not found or already removed.')
        return redirect('patient_clinicians')

    # Revoke the link
    link.status = 'revoked'
    link.revoked_at = timezone.now()
    link.save(update_fields=['status', 'revoked_at', 'updated_at'])
    
    # Get clinician name for success message
    clinician_name = ""
    if link.clinician.first_name and link.clinician.last_name:
        clinician_name = f"{link.clinician.first_name} {link.clinician.last_name}"
    elif link.clinician.profile.first_name and link.clinician.profile.last_name:
        clinician_name = f"{link.clinician.profile.first_name} {link.clinician.profile.last_name}"
    else:
        clinician_name = link.clinician.username
    
    messages.success(request, f'Successfully removed {clinician_name} from your clinician list.')
    return redirect('patient_clinicians')


@login_required
def clinician_request_patient(request, patient_id):
    """Create a request from clinician to patient."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This action is for clinicians only.')
        return redirect('home')

    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('clinician_add_patient')

    try:
        # Use atomic transaction to prevent race conditions
        with transaction.atomic():
            try:
                patient = User.objects.select_for_update().get(id=patient_id, role='patient')
            except User.DoesNotExist:
                messages.error(request, 'Patient not found.')
                return redirect('clinician_add_patient')

            # Check if link already exists
            existing_link = ClinicianLink.objects.filter(
                patient=patient,
                clinician=request.user
            ).first()

            if existing_link:
                if existing_link.status == 'active':
                    messages.info(request, 'You are already connected to this patient.')
                elif existing_link.status == 'pending':
                    messages.info(request, 'Request is already pending approval.')
                else:
                    # Reactivate revoked/expired link
                    existing_link.status = 'pending'
                    existing_link.created_by = request.user
                    existing_link.approved_at = None
                    existing_link.revoked_at = None
                    existing_link.save(update_fields=['status', 'created_by', 'approved_at', 'revoked_at', 'updated_at'])
                    messages.success(request, 'Request re-sent. Awaiting patient approval.')
            else:
                # Create new link
                ClinicianLink.objects.create(
                    patient=patient,
                    clinician=request.user,
                    status='pending',
                    created_by=request.user
                )
                messages.success(request, 'Request sent. Awaiting patient approval.')

    except IntegrityError:
        messages.warning(request, 'Request is being processed.')
        return redirect('clinician_add_patient')

    return redirect('clinician_add_patient')


@login_required
def clinician_patient_overview(request, patient_id):
    """Comprehensive patient overview showing medications, symptoms, and health data."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, User
    from journaling.models import Medication, MedicationLog, JournalEntry, SymptomEntry
    from django.db.models import Avg, Count, Q
    from django.utils import timezone
    from datetime import timedelta
    
    # Check if clinician has permission to view this patient
    clinician_link = ClinicianLink.objects.filter(
        clinician=request.user,
        patient_id=patient_id,
        status='active',
        can_view_journals=True
    ).first()
    
    if not clinician_link:
        messages.error(request, 'Access denied. You do not have permission to view this patient.')
        return redirect('clinician_dashboard')
    
    # Get the patient
    try:
        patient = User.objects.get(id=patient_id, role='patient')
    except User.DoesNotExist:
        messages.error(request, 'Patient not found.')
        return redirect('clinician_dashboard')
    
    # Get patient's current medications
    current_medications = Medication.objects.filter(
        user=patient, 
        is_active=True
    ).order_by('-created_at')
    
    # Get recent medication logs (last 30 days)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent_medication_logs = MedicationLog.objects.filter(
        user=patient,
        actual_time__gte=thirty_days_ago
    ).order_by('-actual_time')[:20]
    
    # Get recent journal entries (last 30 days)
    recent_journal_entries = JournalEntry.objects.filter(
        user=patient,
        created_at__gte=thirty_days_ago
    ).order_by('-created_at')[:10]
    
    # Get recent symptom entries (last 30 days)
    recent_symptom_entries = SymptomEntry.objects.filter(
        user=patient,
        created_at__gte=thirty_days_ago
    ).order_by('-created_at')[:10]
    
    # Calculate medication adherence for each medication
    for medication in current_medications:
        # Get scheduled doses for the last 7 days
        seven_days_ago = timezone.now() - timedelta(days=7)
        scheduled_doses = medication.get_today_dose_status()
        
        # Get actual logs for this medication
        medication_logs = MedicationLog.objects.filter(
            medication=medication,
            actual_time__gte=seven_days_ago
        )
        
        taken_doses = medication_logs.filter(log_type='dose_taken').count()
        missed_doses = medication_logs.filter(log_type='dose_missed').count()
        side_effects = medication_logs.filter(log_type='side_effect').count()
        
        medication.adherence_data = {
            'taken': taken_doses,
            'missed': missed_doses,
            'side_effects': side_effects,
            'adherence_rate': (taken_doses / (taken_doses + missed_doses) * 100) if (taken_doses + missed_doses) > 0 else 0
        }
    
    # Calculate overall health metrics
    recent_entries = JournalEntry.objects.filter(
        user=patient,
        created_at__gte=thirty_days_ago
    )
    
    # Average mood and energy levels (convert CharField to integer for averaging)
    from django.db.models import Case, When, IntegerField, Avg
    
    avg_mood = recent_entries.filter(mood_level__isnull=False).aggregate(
        avg_mood=Avg(
            Case(
                When(mood_level='1', then=1),
                When(mood_level='2', then=2),
                When(mood_level='3', then=3),
                When(mood_level='4', then=4),
                When(mood_level='5', then=5),
                default=3,
                output_field=IntegerField()
            )
        )
    )['avg_mood'] or 0
    
    avg_energy = recent_entries.filter(energy_level__isnull=False).aggregate(
        avg_energy=Avg(
            Case(
                When(energy_level='1', then=1),
                When(energy_level='2', then=2),
                When(energy_level='3', then=3),
                When(energy_level='4', then=4),
                When(energy_level='5', then=5),
                default=3,
                output_field=IntegerField()
            )
        )
    )['avg_energy'] or 0
    
    # Average symptom severity
    avg_symptom_severity = recent_entries.filter(symptom_severity__isnull=False).aggregate(
        avg_severity=Avg('symptom_severity')
    )['avg_severity'] or 0
    
    # Count of entries by type
    entry_counts = {
        'total_entries': recent_entries.count(),
        'text_entries': recent_entries.filter(entry_type='text').count(),
        'voice_entries': recent_entries.filter(entry_type='voice').count(),
        'symptom_entries': recent_symptom_entries.count(),
    }
    
    # Get most common symptoms
    all_symptoms = []
    for entry in recent_symptom_entries:
        if entry.symptoms:
            all_symptoms.extend(entry.symptoms.keys())
    
    from collections import Counter
    common_symptoms = Counter(all_symptoms).most_common(5)
    
    context = {
        'patient': patient,
        'clinician_link': clinician_link,
        'current_medications': current_medications,
        'recent_medication_logs': recent_medication_logs,
        'recent_journal_entries': recent_journal_entries,
        'recent_symptom_entries': recent_symptom_entries,
        'health_metrics': {
            'avg_mood': round(avg_mood, 1) if avg_mood else 'N/A',
            'avg_energy': round(avg_energy, 1) if avg_energy else 'N/A',
            'avg_symptom_severity': round(avg_symptom_severity, 1) if avg_symptom_severity else 'N/A',
        },
        'entry_counts': entry_counts,
        'common_symptoms': common_symptoms,
        'thirty_days_ago': thirty_days_ago,
    }
    
    return render(request, 'roles/clinician/patient_overview.html', context)


@login_required
def clinician_prescribe_medication(request, patient_id):
    """Prescription form - reuse medication_add logic but for specific patient."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, User
    from journaling.models import Medication
    import json
    
    # Check if clinician has permission to prescribe to this patient
    clinician_link = ClinicianLink.objects.filter(
        clinician=request.user,
        patient_id=patient_id,
        status='active',
        can_prescribe_medications=True
    ).first()
    
    if not clinician_link:
        messages.error(request, 'Access denied. You do not have permission to prescribe medications to this patient.')
        return redirect('clinician_dashboard')
    
    # Get the patient
    try:
        patient = User.objects.get(id=patient_id, role='patient')
    except User.DoesNotExist:
        messages.error(request, 'Patient not found.')
        return redirect('clinician_dashboard')
    
    if request.method == 'POST':
        try:
            # Create medication for the patient (reuse existing logic)
            medication = Medication.objects.create(
                user=patient,  # Prescribe to the patient, not the clinician
                name=request.POST.get('name'),
                dosage=request.POST.get('dosage'),
                form=request.POST.get('form'),
                frequency=request.POST.get('frequency'),
                times=json.loads(request.POST.get('times', '[]')),
                days_of_week=json.loads(request.POST.get('days_of_week', '[]')) if request.POST.get('days_of_week') else None,
                instructions=request.POST.get('instructions', ''),
                prescriber_name=f"Dr. {request.user.first_name} {request.user.last_name}".strip() or request.user.username,
                prescription_date=request.POST.get('prescription_date') or None,
                start_date=request.POST.get('start_date'),
                end_date=request.POST.get('end_date') or None,
                is_active=request.POST.get('is_active') == 'on'
            )
            
            messages.success(request, f'Medication "{medication.name}" prescribed successfully to {patient.first_name or patient.username}!')
            return redirect('clinician_dashboard')
            
        except Exception as e:
            messages.error(request, f'Error prescribing medication: {str(e)}')
    
    context = {
        'forms': Medication.Form.choices,
        'frequencies': Medication.Frequency.choices,
        'patient': patient,
    }
    
    return render(request, 'roles/clinician/prescribe_medication.html', context)


@login_required
def clinician_message_patient(request, patient_id):
    """Messaging interface - placeholder for future messaging feature."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, User
    
    # Check if clinician has permission to message this patient
    clinician_link = ClinicianLink.objects.filter(
        clinician=request.user,
        patient_id=patient_id,
        status='active'
    ).first()
    
    if not clinician_link:
        messages.error(request, 'Access denied. You do not have permission to message this patient.')
        return redirect('clinician_dashboard')
    
    # Get the patient
    try:
        patient = User.objects.get(id=patient_id, role='patient')
    except User.DoesNotExist:
        messages.error(request, 'Patient not found.')
        return redirect('clinician_dashboard')
    
    context = {
        'patient': patient,
    }
    
    return render(request, 'roles/clinician/message_patient.html', context)


@login_required
def clinician_patients_list(request):
    """Dedicated patient list page with search, filters, and sorting."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, User
    from journaling.models import JournalEntry, SymptomEntry, Medication
    from django.db.models import Q, Count, Avg, Max
    from django.utils import timezone
    from datetime import timedelta
    
    # Get search and filter parameters
    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', 'all')
    sort_by = request.GET.get('sort', 'name')
    sort_order = request.GET.get('order', 'asc')
    
    # Get active patient links
    patient_links = ClinicianLink.objects.filter(
        clinician=request.user,
        status='active',
        can_view_journals=True
    ).select_related('patient', 'patient__profile')
    
    # Apply search filter
    if search_query:
        patient_links = patient_links.filter(
            Q(patient__first_name__icontains=search_query) |
            Q(patient__last_name__icontains=search_query) |
            Q(patient__username__icontains=search_query) |
            Q(patient__email__icontains=search_query)
        )
    
    # Get patient data with health metrics
    patients_data = []
    thirty_days_ago = timezone.now() - timedelta(days=30)
    
    for link in patient_links:
        patient = link.patient
        
        # Get recent journal entries
        recent_entries = JournalEntry.objects.filter(
            user=patient,
            created_at__gte=thirty_days_ago
        ).order_by('-created_at')
        
        # Get recent symptom entries
        recent_symptoms = SymptomEntry.objects.filter(
            user=patient,
            created_at__gte=thirty_days_ago
        ).order_by('-created_at')
        
        # Get current medications
        current_medications = Medication.objects.filter(
            user=patient,
            is_active=True
        )
        
        # Calculate health metrics
        last_entry = recent_entries.first()
        last_symptom = recent_symptoms.first()
        
        # Calculate average mood and energy
        # Calculate average mood (convert CharField to int for averaging)
        mood_entries = recent_entries.filter(mood_level__isnull=False).exclude(mood_level='')
        if mood_entries.exists():
            mood_values = [int(entry.mood_level) for entry in mood_entries if entry.mood_level.isdigit()]
            avg_mood = sum(mood_values) / len(mood_values) if mood_values else 0
        else:
            avg_mood = 0
        
        # Calculate average energy (convert CharField to int for averaging)
        energy_entries = recent_entries.filter(energy_level__isnull=False).exclude(energy_level='')
        if energy_entries.exists():
            energy_values = [int(entry.energy_level) for entry in energy_entries if entry.energy_level.isdigit()]
            avg_energy = sum(energy_values) / len(energy_values) if energy_values else 0
        else:
            avg_energy = 0
        
        # Calculate medication adherence
        total_medications = current_medications.count()
        adherence_rate = 0
        if total_medications > 0:
            # Simple adherence calculation - in real app, this would be more sophisticated
            adherence_rate = 85  # Placeholder
        
        # Determine health status
        health_status = 'stable'
        if last_symptom and last_symptom.overall_severity and last_symptom.overall_severity > 7:
            health_status = 'needs_attention'
        elif avg_mood and avg_mood < 3:
            health_status = 'needs_attention'
        elif adherence_rate < 70:
            health_status = 'needs_attention'
        
        patients_data.append({
            'patient': patient,
            'link': link,
            'last_entry': last_entry,
            'last_symptom': last_symptom,
            'avg_mood': round(avg_mood, 1) if avg_mood else 'N/A',
            'avg_energy': round(avg_energy, 1) if avg_energy else 'N/A',
            'adherence_rate': adherence_rate,
            'health_status': health_status,
            'medication_count': total_medications,
            'recent_entries_count': recent_entries.count(),
        })
    
    # Apply status filter
    if status_filter != 'all':
        patients_data = [p for p in patients_data if p['health_status'] == status_filter]
    
    # Apply sorting
    if sort_by == 'name':
        patients_data.sort(key=lambda x: f"{x['patient'].first_name or ''} {x['patient'].last_name or ''} {x['patient'].username}".strip(), reverse=(sort_order == 'desc'))
    elif sort_by == 'last_activity':
        patients_data.sort(key=lambda x: x['last_entry'].created_at if x['last_entry'] else timezone.now() - timedelta(days=365), reverse=(sort_order == 'desc'))
    elif sort_by == 'health_status':
        status_order = {'needs_attention': 0, 'stable': 1}
        patients_data.sort(key=lambda x: status_order.get(x['health_status'], 2), reverse=(sort_order == 'desc'))
    
    context = {
        'patients_data': patients_data,
        'search_query': search_query,
        'status_filter': status_filter,
        'sort_by': sort_by,
        'sort_order': sort_order,
        'total_patients': len(patients_data),
    }
    
    return render(request, 'roles/clinician/patient_list.html', context)


@login_required
def clinician_analytics(request):
    """Comprehensive analytics dashboard with population health metrics and trend charts."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, User
    from journaling.models import JournalEntry, SymptomEntry, Medication, MedicationLog
    from django.db.models import Q, Count, Avg, Max, Min
    from django.utils import timezone
    from datetime import timedelta
    import json
    
    # Get date range filter
    days_back = int(request.GET.get('days', 30))
    start_date = timezone.now() - timedelta(days=days_back)
    
    # Get active patient links
    patient_links = ClinicianLink.objects.filter(
        clinician=request.user,
        status='active',
        can_view_journals=True
    ).select_related('patient')
    
    patient_ids = [link.patient_id for link in patient_links]
    
    if not patient_ids:
        context = {
            'total_patients': 0,
            'no_data': True,
            'days_back': days_back,
        }
        return render(request, 'roles/clinician/analytics.html', context)
    
    # Population Health Metrics
    total_patients = len(patient_ids)
    
    # Get recent journal entries for all patients
    recent_entries = JournalEntry.objects.filter(
        user_id__in=patient_ids,
        created_at__gte=start_date
    )
    
    # Get recent symptom entries
    recent_symptoms = SymptomEntry.objects.filter(
        user_id__in=patient_ids,
        created_at__gte=start_date
    )
    
    # Get current medications
    current_medications = Medication.objects.filter(
        user_id__in=patient_ids,
        is_active=True
    )
    
    # Calculate average mood and energy levels
    avg_mood = recent_entries.filter(mood_level__isnull=False).aggregate(
        avg_mood=Avg('mood_level')
    )['avg_mood'] or 0
    
    avg_energy = recent_entries.filter(energy_level__isnull=False).aggregate(
        avg_energy=Avg('energy_level')
    )['avg_energy'] or 0
    
    # Calculate medication adherence (simplified)
    total_medications = current_medications.count()
    adherence_rate = 85  # Placeholder - in real app, calculate from MedicationLog
    
    # Most common symptoms
    all_symptoms = []
    for entry in recent_symptoms:
        if entry.symptoms:
            if isinstance(entry.symptoms, str):
                try:
                    symptoms_dict = json.loads(entry.symptoms)
                except json.JSONDecodeError:
                    continue
            else:
                symptoms_dict = entry.symptoms
            
            for symptom, severity in symptoms_dict.items():
                all_symptoms.append(symptom)
    
    from collections import Counter
    common_symptoms = Counter(all_symptoms).most_common(5)
    
    # Trend data for charts
    # Group data by day for trend analysis
    daily_data = {}
    for i in range(days_back):
        date = (timezone.now() - timedelta(days=i)).date()
        daily_data[date.isoformat()] = {
            'mood': [],
            'energy': [],
            'symptom_severity': [],
            'entries_count': 0,
        }
    
    # Populate daily data
    for entry in recent_entries:
        date_key = entry.entry_date.isoformat()
        if date_key in daily_data:
            if entry.mood_level:
                daily_data[date_key]['mood'].append(int(entry.mood_level))
            if entry.energy_level:
                daily_data[date_key]['energy'].append(int(entry.energy_level))
            daily_data[date_key]['entries_count'] += 1
    
    for entry in recent_symptoms:
        date_key = entry.entry_date.isoformat()
        if date_key in daily_data and entry.overall_severity:
            daily_data[date_key]['symptom_severity'].append(entry.overall_severity)
    
    # Calculate daily averages
    trend_data = {
        'dates': [],
        'mood': [],
        'energy': [],
        'symptom_severity': [],
        'entries_count': [],
    }
    
    for date_str in sorted(daily_data.keys()):
        data = daily_data[date_str]
        trend_data['dates'].append(date_str)
        trend_data['mood'].append(round(sum(data['mood']) / len(data['mood']), 1) if data['mood'] else 0)
        trend_data['energy'].append(round(sum(data['energy']) / len(data['energy']), 1) if data['energy'] else 0)
        trend_data['symptom_severity'].append(round(sum(data['symptom_severity']) / len(data['symptom_severity']), 1) if data['symptom_severity'] else 0)
        trend_data['entries_count'].append(data['entries_count'])
    
    # Risk stratification
    patients_needing_attention = 0
    high_symptom_alerts = 0
    low_adherence_warnings = 0
    
    for link in patient_links:
        patient = link.patient
        
        # Check for high symptom severity
        recent_patient_symptoms = SymptomEntry.objects.filter(
            user=patient,
            created_at__gte=start_date,
            overall_severity__gte=7
        ).count()
        
        if recent_patient_symptoms > 0:
            high_symptom_alerts += 1
            patients_needing_attention += 1
        
        # Check for low mood
        recent_patient_entries = JournalEntry.objects.filter(
            user=patient,
            created_at__gte=start_date,
            mood_level__lte='2'
        ).count()
        
        if recent_patient_entries > 0:
            patients_needing_attention += 1
        
        # Check for low adherence (placeholder)
        if adherence_rate < 70:
            low_adherence_warnings += 1
    
    context = {
        'total_patients': total_patients,
        'avg_mood': round(avg_mood, 1) if avg_mood else 'N/A',
        'avg_energy': round(avg_energy, 1) if avg_energy else 'N/A',
        'adherence_rate': adherence_rate,
        'common_symptoms': common_symptoms,
        'trend_data': json.dumps(trend_data),
        'patients_needing_attention': patients_needing_attention,
        'high_symptom_alerts': high_symptom_alerts,
        'low_adherence_warnings': low_adherence_warnings,
        'days_back': days_back,
        'no_data': False,
    }
    
    return render(request, 'roles/clinician/analytics.html', context)


@login_required
def clinician_treatment_plans(request):
    """Patient selection page for treatment plan management."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, User
    from journaling.models import Medication
    from django.db.models import Q
    
    # Get search parameter
    search_query = request.GET.get('q', '').strip()
    
    # Get active patient links
    patient_links = ClinicianLink.objects.filter(
        clinician=request.user,
        status='active',
        can_view_journals=True
    ).select_related('patient', 'patient__profile')
    
    # Apply search filter
    if search_query:
        patient_links = patient_links.filter(
            Q(patient__first_name__icontains=search_query) |
            Q(patient__last_name__icontains=search_query) |
            Q(patient__username__icontains=search_query) |
            Q(patient__email__icontains=search_query)
        )
    
    # Get treatment plan data for each patient
    patients_data = []
    for link in patient_links:
        patient = link.patient
        
        # Get current medications
        current_medications = Medication.objects.filter(
            user=patient,
            is_active=True
        )
        
        # Get total medications (active + inactive)
        total_medications = Medication.objects.filter(user=patient).count()
        
        patients_data.append({
            'patient': patient,
            'link': link,
            'current_medications': current_medications,
            'medication_count': current_medications.count(),
            'total_medications': total_medications,
        })
    
    context = {
        'patients_data': patients_data,
        'search_query': search_query,
        'total_patients': len(patients_data),
    }
    
    return render(request, 'roles/clinician/treatment_plans.html', context)


@login_required
def clinician_patient_treatment_plan(request, patient_id):
    """Individual patient treatment plan management."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, User
    from journaling.models import Medication, MedicationLog, JournalEntry, SymptomEntry
    from django.db.models import Avg, Count
    from django.utils import timezone
    from datetime import timedelta
    
    # Check if clinician has permission to view this patient
    clinician_link = ClinicianLink.objects.filter(
        clinician=request.user,
        patient_id=patient_id,
        status='active',
        can_view_journals=True
    ).first()
    
    if not clinician_link:
        messages.error(request, 'Access denied. You do not have permission to view this patient.')
        return redirect('clinician_treatment_plans')
    
    # Get the patient
    try:
        patient = User.objects.get(id=patient_id, role='patient')
    except User.DoesNotExist:
        messages.error(request, 'Patient not found.')
        return redirect('clinician_treatment_plans')
    
    # Get current medications with adherence data
    current_medications = Medication.objects.filter(
        user=patient,
        is_active=True
    ).order_by('-created_at')
    
    # Calculate adherence for each medication
    thirty_days_ago = timezone.now() - timedelta(days=30)
    for medication in current_medications:
        # Get recent logs for this medication
        recent_logs = MedicationLog.objects.filter(
            medication=medication,
            actual_time__gte=thirty_days_ago
        )
        
        taken_doses = recent_logs.filter(log_type='dose_taken').count()
        missed_doses = recent_logs.filter(log_type='dose_missed').count()
        side_effects = recent_logs.filter(log_type='side_effect').count()
        
        total_doses = taken_doses + missed_doses
        adherence_rate = (taken_doses / total_doses * 100) if total_doses > 0 else 0
        
        medication.adherence_data = {
            'taken': taken_doses,
            'missed': missed_doses,
            'side_effects': side_effects,
            'adherence_rate': round(adherence_rate, 1),
        }
    
    # Get recent symptom entries for timeline
    recent_symptoms = SymptomEntry.objects.filter(
        user=patient,
        created_at__gte=thirty_days_ago
    ).order_by('-created_at')[:10]
    
    # Get recent journal entries
    recent_entries = JournalEntry.objects.filter(
        user=patient,
        created_at__gte=thirty_days_ago
    ).order_by('-created_at')[:10]
    
    # Calculate treatment effectiveness metrics
    avg_mood = recent_entries.filter(mood_level__isnull=False).aggregate(
        avg_mood=Avg('mood_level')
    )['avg_mood'] or 0
    
    avg_energy = recent_entries.filter(energy_level__isnull=False).aggregate(
        avg_energy=Avg('energy_level')
    )['avg_energy'] or 0
    
    avg_symptom_severity = recent_symptoms.aggregate(
        avg_severity=Avg('overall_severity')
    )['avg_severity'] or 0
    
    # Get treatment history (all medications)
    treatment_history = Medication.objects.filter(
        user=patient
    ).order_by('-created_at')
    
    context = {
        'patient': patient,
        'clinician_link': clinician_link,
        'current_medications': current_medications,
        'recent_symptoms': recent_symptoms,
        'recent_entries': recent_entries,
        'treatment_history': treatment_history,
        'health_metrics': {
            'avg_mood': round(avg_mood, 1) if avg_mood else 'N/A',
            'avg_energy': round(avg_energy, 1) if avg_energy else 'N/A',
            'avg_symptom_severity': round(avg_symptom_severity, 1) if avg_symptom_severity else 'N/A',
        },
        'thirty_days_ago': thirty_days_ago,
    }
    
    return render(request, 'roles/clinician/patient_treatment_plan.html', context)


# =============================================================================
# CLINICIAN APPOINTMENT MANAGEMENT
# =============================================================================

@login_required
def clinician_schedule_list(request):
    """
    Display calendar view of all appointments for the clinician.
    """
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, CareAppointment, AppointmentParticipant
    from django.utils import timezone
    from datetime import datetime
    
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
    
    # Get appointments for the month where clinician is either:
    # 1. The primary caregiver (if they have caregiver role)
    # 2. A participant in the appointment
    start_date = datetime(year, month, 1).date()
    if month == 12:
        end_date = datetime(year + 1, 1, 1).date()
    else:
        end_date = datetime(year, month + 1, 1).date()
    
    # Get appointments where clinician is the primary caregiver
    primary_appointments = CareAppointment.objects.filter(
        caregiver=request.user,
        start_time__date__gte=start_date,
        start_time__date__lt=end_date
    ).order_by('start_time')
    
    # Get appointments where clinician is a participant
    participant_appointments = CareAppointment.objects.filter(
        participants__participant=request.user,
        start_time__date__gte=start_date,
        start_time__date__lt=end_date
    ).order_by('start_time')
    
    # Combine and deduplicate
    all_appointments = (primary_appointments | participant_appointments).distinct()
    
    # Get linked patients for filter
    linked_patients = User.objects.filter(
        clinician_links_as_patient__clinician=request.user,
        clinician_links_as_patient__status='active'
    ).distinct()
    
    context = {
        'appointments': all_appointments,
        'linked_patients': linked_patients,
        'current_month': month,
        'current_year': year,
        'today': today,
    }
    
    return render(request, 'roles/clinician/schedule.html', context)


@login_required
def clinician_schedule_create(request):
    """
    Create a new appointment for a patient.
    """
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import ClinicianLink, CareAppointment, AppointmentParticipant
    from django.utils import timezone
    from datetime import datetime
    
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
                return redirect('clinician_schedule_create')
            
            # Parse datetime strings
            start_time = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
            end_time = datetime.fromisoformat(end_time_str.replace('Z', '+00:00'))
            
            # Validate patient relationship
            patient = get_object_or_404(
                User,
                id=patient_id,
                clinician_links_as_patient__clinician=request.user,
                clinician_links_as_patient__status='active'
            )
            
            # Create appointment with clinician as caregiver (for compatibility)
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
                caregiver=request.user,  # Clinician acts as primary caregiver for the appointment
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
            return redirect('clinician_schedule_detail', appointment_id=appointment.id)
            
        except Exception as e:
            messages.error(request, f'Error creating appointment: {str(e)}')
    
    # Get linked patients and potential participants
    linked_patients = User.objects.filter(
        clinician_links_as_patient__clinician=request.user,
        clinician_links_as_patient__status='active'
    ).distinct()
    
    caregivers = User.objects.filter(role='caregiver')
    
    context = {
        'linked_patients': linked_patients,
        'caregivers': caregivers,
        'appointment_types': CareAppointment.AppointmentType.choices,
    }
    
    return render(request, 'roles/clinician/schedule_form.html', context)


@login_required
def clinician_schedule_detail(request, appointment_id):
    """
    View and edit appointment details.
    """
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import CareAppointment, AppointmentParticipant
    
    appointment = get_object_or_404(
        CareAppointment,
        id=appointment_id
    )
    
    # Check if clinician has access to this appointment
    has_access = (
        appointment.caregiver == request.user or
        appointment.participants.filter(participant=request.user).exists()
    )
    
    if not has_access:
        messages.error(request, 'You do not have access to this appointment.')
        return redirect('clinician_schedule')
    
    participants = appointment.participants.all()
    
    context = {
        'appointment': appointment,
        'participants': participants,
    }
    
    return render(request, 'roles/clinician/schedule_detail.html', context)


@login_required
@require_http_methods(["POST"])
def clinician_schedule_confirm(request, appointment_id):
    """
    Confirm an appointment.
    """
    if request.user.role != 'clinician':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    from authentication.models import CareAppointment
    
    try:
        appointment = get_object_or_404(CareAppointment, id=appointment_id)
        
        # Check if clinician has access
        has_access = (
            appointment.caregiver == request.user or
            appointment.participants.filter(participant=request.user).exists()
        )
        
        if not has_access:
            return JsonResponse({'error': 'Access denied'}, status=403)
        
        appointment.status = 'confirmed'
        appointment.caregiver_confirmed = True
        appointment.save()
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def clinician_schedule_cancel(request, appointment_id):
    """
    Cancel an appointment.
    """
    if request.user.role != 'clinician':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    from authentication.models import CareAppointment
    from django.utils import timezone
    
    try:
        appointment = get_object_or_404(CareAppointment, id=appointment_id)
        
        # Check if clinician has access
        has_access = (
            appointment.caregiver == request.user or
            appointment.participants.filter(participant=request.user).exists()
        )
        
        if not has_access:
            return JsonResponse({'error': 'Access denied'}, status=403)
        
        reason = request.POST.get('reason', '')
        appointment.cancel(reason)
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def clinician_schedule_api_events(request):
    """
    JSON API endpoint for calendar events.
    """
    if request.user.role != 'clinician':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    from authentication.models import CareAppointment
    from datetime import datetime
    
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
    
    # Get appointments in date range where clinician has access
    primary_appointments = CareAppointment.objects.filter(
        caregiver=request.user,
        start_time__gte=start_date,
        start_time__lt=end_date
    )
    
    participant_appointments = CareAppointment.objects.filter(
        participants__participant=request.user,
        start_time__gte=start_date,
        start_time__lt=end_date
    )
    
    appointments = (primary_appointments | participant_appointments).distinct()
    
    # Format events for calendar
    events = []
    for appointment in appointments:
        events.append({
            'id': str(appointment.id),
            'title': appointment.title,
            'start': appointment.start_time.isoformat(),
            'end': appointment.end_time.isoformat(),
            'allDay': False,
            'backgroundColor': _get_clinician_appointment_color(appointment),
            'borderColor': _get_clinician_appointment_color(appointment),
            'textColor': '#ffffff',
            'extendedProps': {
                'appointment_type': appointment.appointment_type,
                'status': appointment.status,
                'location': appointment.location,
                'patient': appointment.patient.username,
            }
        })
    
    return JsonResponse(events, safe=False)


@login_required
def clinician_alerts_list(request):
    """
    Display all alerts for the clinician with filtering options.
    """
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This area is for clinicians only.')
        return redirect('home')
    
    from authentication.models import CaregiverAlert, ClinicianLink
    from django.core.paginator import Paginator
    from django.db.models import Q
    
    # Get all alerts for this clinician
    alerts = CaregiverAlert.objects.filter(
        Q(caregiver=request.user) | Q(patient__clinicianlink__clinician=request.user)
    ).order_by('-created_at')
    
    # Filter options
    alert_type = request.GET.get('type', '')
    severity = request.GET.get('severity', '')
    status = request.GET.get('status', '')
    
    if alert_type:
        alerts = alerts.filter(alert_type=alert_type)
    if severity:
        alerts = alerts.filter(severity=severity)
    if status == 'read':
        alerts = alerts.filter(is_read=True)
    elif status == 'unread':
        alerts = alerts.filter(is_read=False)
    
    # Pagination
    paginator = Paginator(alerts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get alert statistics
    total_alerts = alerts.count()
    unread_count = alerts.filter(is_read=False).count()
    urgent_count = alerts.filter(severity__in=['urgent', 'emergency'], is_read=False).count()
    
    # Get alert types and severities for filter dropdowns
    alert_types = CaregiverAlert.AlertType.choices
    severity_levels = CaregiverAlert.SeverityLevel.choices
    
    context = {
        'page_obj': page_obj,
        'total_alerts': total_alerts,
        'unread_count': unread_count,
        'urgent_count': urgent_count,
        'alert_types': alert_types,
        'severity_levels': severity_levels,
        'current_filters': {
            'type': alert_type,
            'severity': severity,
            'status': status,
        }
    }
    
    return render(request, 'roles/clinician/alerts.html', context)


@login_required
def mark_alert_read(request, alert_id):
    """
    Mark an alert as read.
    """
    if request.user.role not in ['clinician', 'caregiver']:
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    try:
        from authentication.models import CaregiverAlert
        
        alert = CaregiverAlert.objects.get(
            id=alert_id,
            caregiver=request.user
        )
        alert.is_read = True
        alert.save()
        
        return JsonResponse({'success': True})
    except CaregiverAlert.DoesNotExist:
        return JsonResponse({'error': 'Alert not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def _get_clinician_appointment_color(appointment):
    """Get color for appointment based on type and status."""
    if appointment.status == 'cancelled':
        return '#6B7280'
    elif appointment.status == 'completed':
        return '#3B82F6'
    elif appointment.status == 'confirmed':
        return '#10B981'
    elif appointment.status == 'pending':
        return '#F59E0B'
    else:
        return '#8B5CF6'