"""
Patient Privacy Settings Views

Handles privacy settings management for patients to control
what data can be shared with caregivers and clinicians.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from .models import PatientPrivacySettings, User


@login_required
def privacy_settings(request):
    """
    Display and manage patient privacy settings.
    """
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This area is for patients only.')
        return redirect('home')
    
    # Get or create privacy settings for the patient
    privacy_settings, created = PatientPrivacySettings.objects.get_or_create(
        patient=request.user,
        defaults={'privacy_level': PatientPrivacySettings.PrivacyLevel.MODERATE}
    )
    
    if request.method == 'POST':
        # Update privacy level
        new_privacy_level = request.POST.get('privacy_level')
        if new_privacy_level in [choice[0] for choice in PatientPrivacySettings.PrivacyLevel.choices]:
            privacy_settings.privacy_level = new_privacy_level
            privacy_settings.update_from_privacy_level()
        
        # Update specific permissions
        privacy_settings.share_journal_entries = request.POST.get('share_journal_entries') == 'on'
        privacy_settings.share_symptom_logs = request.POST.get('share_symptom_logs') == 'on'
        privacy_settings.share_medication_data = request.POST.get('share_medication_data') == 'on'
        privacy_settings.share_mood_energy = request.POST.get('share_mood_energy') == 'on'
        privacy_settings.share_ai_chats = request.POST.get('share_ai_chats') == 'on'
        privacy_settings.share_appointment_data = request.POST.get('share_appointment_data') == 'on'
        
        # Update alert preferences
        privacy_settings.allow_health_alerts = request.POST.get('allow_health_alerts') == 'on'
        privacy_settings.allow_medication_reminders = request.POST.get('allow_medication_reminders') == 'on'
        privacy_settings.allow_emergency_alerts = request.POST.get('allow_emergency_alerts') == 'on'
        
        # Update data retention
        try:
            retention_days = int(request.POST.get('data_retention_days', 365))
            if 30 <= retention_days <= 1095:  # 1 month to 3 years
                privacy_settings.data_retention_days = retention_days
        except ValueError:
            pass
        
        privacy_settings.last_reviewed_at = timezone.now()
        privacy_settings.save()
        
        messages.success(request, 'Privacy settings updated successfully.')
        return redirect('privacy_settings')
    
    # Get current caregivers and clinicians for context
    from .models import CaregiverLink, ClinicianLink
    caregiver_links = CaregiverLink.objects.filter(
        patient=request.user,
        status='active'
    ).select_related('caregiver')
    
    clinician_links = ClinicianLink.objects.filter(
        patient=request.user,
        status='active'
    ).select_related('clinician')
    
    context = {
        'privacy_settings': privacy_settings,
        'caregiver_links': caregiver_links,
        'clinician_links': clinician_links,
        'privacy_levels': PatientPrivacySettings.PrivacyLevel.choices,
    }
    
    return render(request, 'authentication/privacy_settings.html', context)


@login_required
@require_http_methods(["POST"])
def update_privacy_level(request):
    """
    Update privacy level via AJAX.
    """
    if request.user.role != 'patient':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    privacy_level = request.POST.get('privacy_level')
    if privacy_level not in [choice[0] for choice in PatientPrivacySettings.PrivacyLevel.choices]:
        return JsonResponse({'error': 'Invalid privacy level'}, status=400)
    
    privacy_settings, created = PatientPrivacySettings.objects.get_or_create(
        patient=request.user,
        defaults={'privacy_level': privacy_level}
    )
    
    privacy_settings.privacy_level = privacy_level
    privacy_settings.update_from_privacy_level()
    privacy_settings.last_reviewed_at = timezone.now()
    privacy_settings.save()
    
    return JsonResponse({
        'success': True,
        'privacy_level': privacy_settings.get_privacy_level_display(),
        'permissions': privacy_settings.get_effective_permissions('caregiver')
    })


@login_required
@require_http_methods(["POST"])
def toggle_data_sharing(request):
    """
    Toggle specific data sharing permission via AJAX.
    """
    if request.user.role != 'patient':
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    permission = request.POST.get('permission')
    enabled = request.POST.get('enabled') == 'true'
    
    valid_permissions = [
        'share_journal_entries', 'share_symptom_logs', 'share_medication_data',
        'share_mood_energy', 'share_ai_chats', 'share_appointment_data',
        'allow_health_alerts', 'allow_medication_reminders', 'allow_emergency_alerts'
    ]
    
    if permission not in valid_permissions:
        return JsonResponse({'error': 'Invalid permission'}, status=400)
    
    privacy_settings, created = PatientPrivacySettings.objects.get_or_create(
        patient=request.user,
        defaults={'privacy_level': PatientPrivacySettings.PrivacyLevel.MODERATE}
    )
    
    setattr(privacy_settings, permission, enabled)
    privacy_settings.last_reviewed_at = timezone.now()
    privacy_settings.save()
    
    return JsonResponse({
        'success': True,
        'permission': permission,
        'enabled': enabled
    })


@login_required
def privacy_preview(request):
    """
    Preview what data caregivers and clinicians can see based on current settings.
    """
    if request.user.role != 'patient':
        messages.error(request, 'Access denied. This area is for patients only.')
        return redirect('home')
    
    privacy_settings, created = PatientPrivacySettings.objects.get_or_create(
        patient=request.user,
        defaults={'privacy_level': PatientPrivacySettings.PrivacyLevel.MODERATE}
    )
    
    # Get sample data to show what would be visible
    from journaling.models import JournalEntry, SymptomEntry, MedicationLog, Medication
    from datetime import timedelta
    
    sample_date = timezone.now().date() - timedelta(days=7)
    
    # Sample journal entries
    journal_entries = JournalEntry.objects.filter(
        user=request.user,
        created_at__date__gte=sample_date
    ).order_by('-created_at')[:3] if privacy_settings.share_journal_entries else []
    
    # Sample symptom entries
    symptom_entries = SymptomEntry.objects.filter(
        user=request.user,
        created_at__date__gte=sample_date
    ).order_by('-created_at')[:3] if privacy_settings.share_symptom_logs else []
    
    # Sample medication data
    medications = Medication.objects.filter(
        user=request.user,
        is_active=True
    )[:3] if privacy_settings.share_medication_data else []
    
    medication_logs = MedicationLog.objects.filter(
        user=request.user,
        actual_time__date__gte=sample_date
    ).order_by('-actual_time')[:5] if privacy_settings.share_medication_data else []
    
    context = {
        'privacy_settings': privacy_settings,
        'caregiver_permissions': privacy_settings.get_effective_permissions('caregiver'),
        'clinician_permissions': privacy_settings.get_effective_permissions('clinician'),
        'sample_data': {
            'journal_entries': journal_entries,
            'symptom_entries': symptom_entries,
            'medications': medications,
            'medication_logs': medication_logs,
        }
    }
    
    return render(request, 'authentication/privacy_preview.html', context)
