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
from authentication.models import Profile, Consent, CaregiverLink
import json

User = get_user_model()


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
    
    # Get linked patients
    linked_patients = CaregiverLink.objects.filter(caregiver=request.user, status='active')
    
    context = {
        'user': request.user,
        'linked_patients': linked_patients,
        'patient_count': linked_patients.count(),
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
        return redirect('add_patient')
    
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
    
    return redirect('add_patient')


@login_required
def clinician_reject_patient(request, request_id):
    """Clinician rejects a patient request."""
    if request.user.role != 'clinician':
        messages.error(request, 'Access denied. This action is for clinicians only.')
        return redirect('home')
    
    if request.method != 'POST':
        messages.error(request, 'Invalid request method.')
        return redirect('add_patient')
    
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
    
    return redirect('add_patient')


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
    """List patients eligible for caregiver requests with search support."""
    if request.user.role != 'caregiver':
        messages.error(request, 'Access denied. This area is for caregivers only.')
        return redirect('home')

    query = request.GET.get('q', '').strip()

    # Patients who have indicated caregiver access (consent) and have no active caregiver
    eligible_patients = User.objects.filter(role='patient') \
        .exclude(caregiver_links_as_patient__status='active') \
        .filter(consents__consent_type='caregiver_access', consents__status__in=['granted', 'pending']) \
        .distinct()

    if query:
        eligible_patients = eligible_patients.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(profile__first_name__icontains=query) |
            Q(profile__last_name__icontains=query)
        )

    # Map pending requests for current caregiver to disable button
    pending_links = CaregiverLink.objects.filter(
        caregiver=request.user, status='pending', patient__in=eligible_patients
    ).values_list('patient_id', flat=True)

    context = {
        'user': request.user,
        'eligible_patients': eligible_patients,
        'query': query,
        'pending_patient_ids': set(pending_links),
    }

    return render(request, 'roles/caregiver/add_patient.html', context)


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
        patient = User.objects.get(id=patient_id, role='patient')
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
