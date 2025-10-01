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
from django.db import models
from authentication.models import Profile, Consent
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
    """User profile view with role-specific data."""
    from django.contrib.auth import get_user_model
    from journaling.models import JournalEntry, SymptomEntry
    from ai_companion.models import ChatSession
    
    User = get_user_model()
    context = {
        'user': request.user,
    }
    
    if request.user.role == 'patient':
        # Patient-specific data
        journal_entries = JournalEntry.objects.filter(user=request.user)
        symptom_entries = SymptomEntry.objects.filter(user=request.user)
        ai_sessions = ChatSession.objects.filter(user=request.user)
        
        # Calculate progress percentages (assuming 30 entries = 100%)
        journal_progress = min((journal_entries.count() / 30) * 100, 100)
        symptom_progress = min((symptom_entries.count() / 30) * 100, 100)
        ai_progress = min((ai_sessions.count() / 20) * 100, 100)
        
        # Calculate average mood (convert CharField to int for averaging)
        mood_entries = journal_entries.filter(mood_level__isnull=False)
        if mood_entries.exists():
            mood_values = []
            for entry in mood_entries:
                if entry.mood_level and entry.mood_level.isdigit():
                    mood_values.append(int(entry.mood_level))
            avg_mood = sum(mood_values) / len(mood_values) if mood_values else 0
        else:
            avg_mood = 0
        
        context.update({
            'journal_entries_count': journal_entries.count(),
            'symptom_entries_count': symptom_entries.count(),
            'ai_interactions_count': ai_sessions.count(),
            'journal_progress': journal_progress,
            'symptom_progress': symptom_progress,
            'ai_progress': ai_progress,
            'avg_mood': avg_mood,
        })
        
    elif request.user.role == 'clinician':
        # Clinician-specific data
        patients = User.objects.filter(role='patient')
        total_symptoms = SymptomEntry.objects.filter(user__in=patients).count()
        
        context.update({
            'patients': patients,
            'total_symptoms': total_symptoms,
        })
        
    elif request.user.role == 'caregiver':
        # Caregiver-specific data
        patients = User.objects.filter(role='patient')
        total_symptoms = SymptomEntry.objects.filter(user__in=patients).count()
        alerts_count = 0  # Placeholder for alert system
        
        context.update({
            'patients': patients,
            'total_symptoms': total_symptoms,
            'alerts_count': alerts_count,
        })
        
    else:  # Admin
        # Admin-specific data
        total_users = User.objects.count()
        total_entries = JournalEntry.objects.count() + SymptomEntry.objects.count()
        system_health = 95  # Placeholder for system health monitoring
        
        context.update({
            'total_users': total_users,
            'total_entries': total_entries,
            'system_health': system_health,
        })
    
    return render(request, 'authentication/profile.html', context)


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
