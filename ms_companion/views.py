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
from django.db.models import Q
from django.db import transaction, IntegrityError
from authentication.models import Profile, Consent, CaregiverLink, ClinicianLink
import json

# Import caregiver views
from authentication.caregiver_views import *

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
    return render(request, 'authentication/profile.html', {
        'profile': request.user.profile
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
    
    context = {
        'user': request.user,
        'recent_entries': recent_entries,
        'today_mood': today_entry.mood_level if today_entry else None,
        'today_mood_text': today_entry.get_mood_level_display() if today_entry and today_entry.mood_level else 'Neutral',
        'symptom_level': 'medium',  # Placeholder
        'symptom_level_text': 'Medium',
        'journal_streak': journal_streak,
        'ai_chat_count': ai_chat_count,
        'ai_insights': "Keep up the great work with your journaling! I notice you've been consistent with tracking your symptoms.",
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
    
    # Get linked patients
    linked_patients = CaregiverLink.objects.filter(caregiver=request.user, status='active')
    patient_ids = [link.patient.id for link in linked_patients]
    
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
    
    # Get clinician-specific data
    from authentication.models import User
    from journaling.models import JournalEntry
    
    # Get assigned patients (for now, all patients - in real app, this would be based on assignments)
    assigned_patients = User.objects.filter(role='patient')
    
    # Recent patient activity
    recent_entries = JournalEntry.objects.filter(
        user__in=assigned_patients
    ).order_by('-created_at')[:10]
    
    context = {
        'user': request.user,
        'assigned_patients': assigned_patients,
        'patient_count': assigned_patients.count(),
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