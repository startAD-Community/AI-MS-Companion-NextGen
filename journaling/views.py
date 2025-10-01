"""
Journaling views for MS Companion.
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.db.models import Avg, Count
from django.db import models
from django.utils import timezone
from .models import JournalEntry, SymptomCategory, Medication, MedicationLog
import json


@login_required
def dashboard(request):
    """Journal dashboard view."""
    entries = JournalEntry.objects.filter(user=request.user).order_by('-entry_date', '-entry_time')
    
    # Apply filters
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    mood_filter = request.GET.get('mood_filter')
    
    if date_from:
        entries = entries.filter(entry_date__gte=date_from)
    if date_to:
        entries = entries.filter(entry_date__lte=date_to)
    if mood_filter:
        entries = entries.filter(mood_level=mood_filter)
    
    # Pagination
    paginator = Paginator(entries, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistics
    total_entries = JournalEntry.objects.filter(user=request.user).count()
    voice_entries = JournalEntry.objects.filter(user=request.user, entry_type='voice').count()
    image_entries = JournalEntry.objects.filter(user=request.user, entry_type='image').count()
    mixed_entries = JournalEntry.objects.filter(user=request.user, entry_type='mixed').count()
    
    # Calculate streak
    current_streak = 0
    current_date = timezone.now().date()
    while JournalEntry.objects.filter(
        user=request.user,
        entry_date=current_date
    ).exists():
        current_streak += 1
        current_date -= timezone.timedelta(days=1)
    
    # Average mood (convert to numeric for calculation)
    mood_entries = JournalEntry.objects.filter(
        user=request.user,
        mood_level__isnull=False
    ).values_list('mood_level', flat=True)
    
    if mood_entries:
        mood_values = [int(level) for level in mood_entries if level.isdigit()]
        avg_mood = sum(mood_values) / len(mood_values) if mood_values else None
    else:
        avg_mood = None
    
    # Most common mood
    mood_counts = JournalEntry.objects.filter(
        user=request.user,
        mood_level__isnull=False
    ).values('mood_level').annotate(count=Count('mood_level')).order_by('-count')
    
    most_common_mood = None
    if mood_counts:
        mood_level = mood_counts[0]['mood_level']
        mood_choices = dict(JournalEntry.MoodLevel.choices)
        most_common_mood = mood_choices.get(mood_level, 'N/A')
    
    # Recent mood and energy
    recent_entry = JournalEntry.objects.filter(user=request.user).first()
    recent_mood = recent_entry.mood_level if recent_entry else None
    recent_mood_display = recent_entry.get_mood_level_display() if recent_entry and recent_entry.mood_level else None
    
    # Last entry date
    last_entry = JournalEntry.objects.filter(user=request.user).first()
    last_entry_date = last_entry.entry_date if last_entry else None
    
    context = {
        'entries': page_obj,
        'total_entries': total_entries,
        'current_streak': current_streak,
        'voice_entries': voice_entries,
        'image_entries': image_entries,
        'mixed_entries': mixed_entries,
        'avg_mood': round(avg_mood, 1) if avg_mood else 0,
        'most_common_mood': most_common_mood,
        'recent_mood': recent_mood,
        'recent_mood_display': recent_mood_display,
        'last_entry_date': last_entry_date,
        'is_paginated': page_obj.has_other_pages(),
        'page_obj': page_obj,
    }
    
    return render(request, 'journaling/dashboard.html', context)


@login_required
def new_entry(request):
    """Create new journal entry."""
    if request.method == 'POST':
        try:
            # Get form data
            title = request.POST.get('title', '')
            content = request.POST.get('content', '')
            mood_level = request.POST.get('mood_level')
            energy_level = request.POST.get('energy_level')
            symptom_severity = request.POST.get('symptom_severity')
            symptoms = request.POST.get('symptoms', '{}')
            tags = request.POST.get('tags', '[]')
            
            # Check if user wants to include symptom tracking
            include_symptoms = request.POST.get('include_symptoms') == 'on'
            
            # Create journal entry
            entry = JournalEntry.objects.create(
                user=request.user,
                title=title,
                content=content,
                mood_level=mood_level if mood_level else None,
                energy_level=energy_level if energy_level else None,
                symptom_severity=int(symptom_severity) if symptom_severity else None,
                symptoms=json.loads(symptoms) if symptoms else None,
                tags=json.loads(tags) if tags else None,
                entry_date=timezone.now().date(),
                entry_time=timezone.now().time(),
                include_symptoms=include_symptoms,
                # MS-specific fields
                mobility_level=int(request.POST.get('mobility_level')) if request.POST.get('mobility_level') else None,
                cognitive_fog=int(request.POST.get('cognitive_fog')) if request.POST.get('cognitive_fog') else None,
                sleep_quality=int(request.POST.get('sleep_quality')) if request.POST.get('sleep_quality') else None,
                stress_level=int(request.POST.get('stress_level')) if request.POST.get('stress_level') else None,
                weather_impact=int(request.POST.get('weather_impact')) if request.POST.get('weather_impact') else None,
                medication_effectiveness=int(request.POST.get('medication_effectiveness')) if request.POST.get('medication_effectiveness') else None,
            )
            
            # If user wants to include symptoms, create a linked symptom entry
            if include_symptoms and symptoms:
                from .models import SymptomEntry
                symptom_data = json.loads(symptoms) if symptoms else {}
                if symptom_data:
                    # Calculate overall severity
                    severity_values = [int(v) for v in symptom_data.values() if str(v).isdigit()]
                    overall_severity = sum(severity_values) // len(severity_values) if severity_values else 0
                    
                    # Create symptom entry
                    symptom_entry = SymptomEntry.objects.create(
                        user=request.user,
                        journal_entry=entry,
                        symptoms=symptom_data,
                        overall_severity=overall_severity,
                        mobility_level=int(request.POST.get('mobility_level')) if request.POST.get('mobility_level') else None,
                        cognitive_fog=int(request.POST.get('cognitive_fog')) if request.POST.get('cognitive_fog') else None,
                        sleep_quality=int(request.POST.get('sleep_quality')) if request.POST.get('sleep_quality') else None,
                        stress_level=int(request.POST.get('stress_level')) if request.POST.get('stress_level') else None,
                        weather_impact=int(request.POST.get('weather_impact')) if request.POST.get('weather_impact') else None,
                        medication_effectiveness=int(request.POST.get('medication_effectiveness')) if request.POST.get('medication_effectiveness') else None,
                        notes=request.POST.get('notes', ''),
                        entry_date=timezone.now().date(),
                        entry_time=timezone.now().time(),
                    )
                    
                    # Link the symptom entry to the journal entry
                    entry.linked_symptom_entry = symptom_entry
                    entry.save()
            
            # Handle file uploads
            if 'image_file' in request.FILES:
                entry.image_file = request.FILES['image_file']
                entry.image_caption = request.POST.get('image_caption', '')
            
            if 'audio_file' in request.FILES:
                entry.audio_file = request.FILES['audio_file']
            
            entry.save()
            
            messages.success(request, 'Journal entry created successfully!')
            return redirect('journaling:view_entry', entry.id)
            
        except Exception as e:
            messages.error(request, f'Error creating journal entry: {str(e)}')
    
    # Get symptom categories for the form
    symptom_categories = SymptomCategory.objects.filter(is_active=True)
    
    context = {
        'symptom_categories': symptom_categories,
        'mood_choices': JournalEntry.MoodLevel.choices,
        'energy_choices': JournalEntry.EnergyLevel.choices,
    }
    
    return render(request, 'journaling/new_entry.html', context)


@login_required
def view_entry(request, entry_id):
    """View journal entry."""
    entry = get_object_or_404(JournalEntry, id=entry_id, user=request.user)
    
    context = {
        'entry': entry,
    }
    
    return render(request, 'journaling/view_entry.html', context)


@login_required
def edit_entry(request, entry_id):
    """Edit journal entry."""
    entry = get_object_or_404(JournalEntry, id=entry_id, user=request.user)
    
    if request.method == 'POST':
        try:
            # Update entry
            entry.title = request.POST.get('title', '')
            entry.content = request.POST.get('content', '')
            entry.mood_level = request.POST.get('mood_level') or None
            entry.energy_level = request.POST.get('energy_level') or None
            entry.symptom_severity = int(request.POST.get('symptom_severity')) if request.POST.get('symptom_severity') else None
            entry.symptoms = json.loads(request.POST.get('symptoms', '{}'))
            entry.tags = json.loads(request.POST.get('tags', '[]'))
            
            # Update MS-specific fields
            entry.mobility_level = int(request.POST.get('mobility_level')) if request.POST.get('mobility_level') else None
            entry.cognitive_fog = int(request.POST.get('cognitive_fog')) if request.POST.get('cognitive_fog') else None
            entry.sleep_quality = int(request.POST.get('sleep_quality')) if request.POST.get('sleep_quality') else None
            entry.stress_level = int(request.POST.get('stress_level')) if request.POST.get('stress_level') else None
            entry.weather_impact = int(request.POST.get('weather_impact')) if request.POST.get('weather_impact') else None
            entry.medication_effectiveness = int(request.POST.get('medication_effectiveness')) if request.POST.get('medication_effectiveness') else None
            
            # Handle file uploads
            if 'image_file' in request.FILES:
                entry.image_file = request.FILES['image_file']
                entry.image_caption = request.POST.get('image_caption', '')
            
            if 'audio_file' in request.FILES:
                entry.audio_file = request.FILES['audio_file']
            
            entry.save()
            
            messages.success(request, 'Journal entry updated successfully!')
            return redirect('journaling:view_entry', entry.id)
            
        except Exception as e:
            messages.error(request, f'Error updating journal entry: {str(e)}')
    
    # Get symptom categories for the form
    symptom_categories = SymptomCategory.objects.filter(is_active=True)
    
    context = {
        'entry': entry,
        'symptom_categories': symptom_categories,
        'mood_choices': JournalEntry.MoodLevel.choices,
        'energy_choices': JournalEntry.EnergyLevel.choices,
    }
    
    return render(request, 'journaling/edit_entry.html', context)


@login_required
def delete_entry(request, entry_id):
    """Delete journal entry."""
    entry = get_object_or_404(JournalEntry, id=entry_id, user=request.user)
    
    if request.method == 'POST':
        entry.delete()
        messages.success(request, 'Journal entry deleted successfully!')
        return redirect('journaling:dashboard')
    
    context = {
        'entry': entry,
    }
    
    return render(request, 'journaling/delete_entry.html', context)


@login_required
def symptoms(request):
    """Symptoms dashboard - shows entries gallery and analytics."""
    
    # Get recent symptom entries (separate from journal entries)
    from .models import SymptomEntry
    recent_symptom_entries = SymptomEntry.objects.filter(
        user=request.user
    ).select_related('journal_entry').order_by('-entry_date', '-entry_time')[:10]
    
    # Calculate symptom statistics from SymptomEntry
    total_entries = SymptomEntry.objects.filter(user=request.user).count()
    avg_severity = SymptomEntry.objects.filter(user=request.user).aggregate(
        avg_sev=models.Avg('overall_severity')
    )['avg_sev'] or 0
    
    # Get most common symptoms from SymptomEntry
    all_symptoms = {}
    for entry in SymptomEntry.objects.filter(user=request.user, symptoms__isnull=False):
        if entry.symptoms:
            for symptom, severity in entry.symptoms.items():
                if symptom not in all_symptoms:
                    all_symptoms[symptom] = {'count': 0, 'total_severity': 0}
                all_symptoms[symptom]['count'] += 1
                all_symptoms[symptom]['total_severity'] += severity
    
    # Calculate averages and sort by frequency
    for symptom, data in all_symptoms.items():
        data['avg_severity'] = round(data['total_severity'] / data['count'], 1)
    
    most_common = sorted(all_symptoms.items(), key=lambda x: x[1]['count'], reverse=True)[:5]
    
    context = {
        'recent_symptom_entries': recent_symptom_entries,
        'total_entries': total_entries,
        'avg_severity': round(avg_severity, 1),
        'most_common': most_common,
    }
    
    return render(request, 'journaling/symptoms.html', context)


@login_required
def log_symptoms(request):
    """Dedicated symptom logging form - separate page for logging symptoms."""
    
    if request.method == 'POST':
        # Handle symptom data saving
        try:
            # Get symptom data from POST
            symptoms_data = {}
            overall_severity = 0
            symptom_count = 0
            
            for key, value in request.POST.items():
                if key.startswith('symptom_') and value and value != '0':
                    category_name = key.replace('symptom_', '').replace('_', ' ')
                    severity = int(value)
                    symptoms_data[category_name] = severity
                    overall_severity += severity
                    symptom_count += 1
            
            if symptoms_data:
                # Calculate average severity
                avg_severity = round(overall_severity / symptom_count) if symptom_count > 0 else 0
                
                # Get MS-specific tracking data
                mobility_level = request.POST.get('mobility_level')
                cognitive_fog = request.POST.get('cognitive_fog')
                sleep_quality = request.POST.get('sleep_quality')
                stress_level = request.POST.get('stress_level')
                weather_impact = request.POST.get('weather_impact')
                medication_effectiveness = request.POST.get('medication_effectiveness')
                notes = request.POST.get('notes', '')
                
                # Create a dedicated symptom entry (NOT a journal entry)
                from .models import SymptomEntry
                SymptomEntry.objects.create(
                    user=request.user,
                    symptoms=symptoms_data,
                    overall_severity=avg_severity,
                    mobility_level=int(mobility_level) if mobility_level else None,
                    cognitive_fog=int(cognitive_fog) if cognitive_fog else None,
                    sleep_quality=int(sleep_quality) if sleep_quality else None,
                    stress_level=int(stress_level) if stress_level else None,
                    weather_impact=int(weather_impact) if weather_impact else None,
                    medication_effectiveness=int(medication_effectiveness) if medication_effectiveness else None,
                    notes=notes,
                    entry_date=timezone.now().date(),
                    entry_time=timezone.now().time()
                )
                
                messages.success(request, f'Successfully saved {symptom_count} symptoms!')
                return redirect('journaling:symptoms')
            else:
                messages.warning(request, 'Please select at least one symptom to track.')
                
        except Exception as e:
            messages.error(request, f'Error saving symptoms: {str(e)}')
    
    # Get symptom categories
    symptom_categories = SymptomCategory.objects.filter(is_active=True).order_by('sort_order')
    
    context = {
        'symptom_categories': symptom_categories,
    }
    
    return render(request, 'journaling/log_symptoms_hardcoded.html', context)


@login_required
def analytics(request):
    """Enhanced analytics and insights view with MS-specific data."""
    # Get user's journal entries
    entries = JournalEntry.objects.filter(user=request.user)
    symptom_entries = entries.filter(symptom_severity__isnull=False)
    
    # Mood trends
    mood_data = []
    for choice in JournalEntry.MoodLevel.choices:
        count = entries.filter(mood_level=choice[0]).count()
        mood_data.append({
            'mood': choice[1],
            'count': count
        })
    
    # Symptom severity trends
    symptom_data = []
    for i in range(1, 11):
        count = symptom_entries.filter(symptom_severity=i).count()
        symptom_data.append({
            'severity': i,
            'count': count
        })
    
    # Monthly entries
    monthly_entries = []
    for i in range(12):
        month = timezone.now().month - i
        year = timezone.now().year
        if month <= 0:
            month += 12
            year -= 1
        
        count = entries.filter(
            entry_date__year=year,
            entry_date__month=month
        ).count()
        
        monthly_entries.append({
            'month': f"{year}-{month:02d}",
            'count': count
        })
    
    monthly_entries.reverse()
    
    # MS-specific analytics
    ms_analytics = {}
    
    # Get all symptoms and their patterns
    all_symptoms = {}
    for entry in symptom_entries:
        if entry.symptoms:
            for symptom, severity in entry.symptoms.items():
                if symptom not in all_symptoms:
                    all_symptoms[symptom] = {
                        'count': 0, 
                        'total_severity': 0, 
                        'dates': [],
                        'severities': []
                    }
                all_symptoms[symptom]['count'] += 1
                all_symptoms[symptom]['total_severity'] += severity
                all_symptoms[symptom]['dates'].append(entry.entry_date)
                all_symptoms[symptom]['severities'].append(severity)
    
    # Calculate trends for each symptom
    for symptom, data in all_symptoms.items():
        if len(data['severities']) >= 3:  # Need at least 3 data points for trend
            # Calculate trend (simple linear regression)
            n = len(data['severities'])
            x_sum = sum(range(n))
            y_sum = sum(data['severities'])
            xy_sum = sum(i * data['severities'][i] for i in range(n))
            x2_sum = sum(i * i for i in range(n))
            
            if n * x2_sum - x_sum * x_sum != 0:
                slope = (n * xy_sum - x_sum * y_sum) / (n * x2_sum - x_sum * x_sum)
                trend = "improving" if slope < -0.1 else "worsening" if slope > 0.1 else "stable"
            else:
                trend = "stable"
        else:
            trend = "insufficient_data"
        
        ms_analytics[symptom] = {
            'frequency': data['count'],
            'avg_severity': round(data['total_severity'] / data['count'], 1),
            'trend': trend,
            'max_severity': max(data['severities']),
            'min_severity': min(data['severities'])
        }
    
    # Sort symptoms by frequency
    sorted_symptoms = sorted(ms_analytics.items(), key=lambda x: x[1]['frequency'], reverse=True)
    
    # Get symptom categories for context
    symptom_categories = SymptomCategory.objects.filter(is_active=True).order_by('sort_order')
    
    context = {
        'mood_data': mood_data,
        'symptom_data': symptom_data,
        'monthly_entries': monthly_entries,
        'ms_analytics': ms_analytics,
        'sorted_symptoms': sorted_symptoms,
        'symptom_categories': symptom_categories,
        'total_symptom_entries': symptom_entries.count(),
        'total_entries': entries.count(),
    }
    
    return render(request, 'journaling/analytics.html', context)


# Medication Management Views

@login_required
def medication_dashboard(request):
    """Medication dashboard showing current medications and recent logs."""
    # Get active medications
    medications = Medication.objects.filter(user=request.user, is_active=True).order_by('-created_at')
    
    # Get today's dose status for each medication
    for medication in medications:
        medication.dose_status = medication.get_today_dose_status()
    
    # Get recent logs for all medications
    recent_logs = MedicationLog.objects.filter(
        user=request.user
    ).order_by('-actual_time')[:10]
    
    # Get today's scheduled doses (simplified for now)
    today = timezone.now().date()
    today_logs = MedicationLog.objects.filter(
        user=request.user,
        actual_time__date=today
    ).order_by('-actual_time')
    
    # Calculate overall daily statistics
    total_scheduled = sum(med.dose_status['scheduled_count'] for med in medications)
    total_taken = sum(med.dose_status['taken_count'] for med in medications)
    total_missed = sum(med.dose_status['missed_count'] for med in medications)
    total_remaining = sum(med.dose_status['remaining_count'] for med in medications)
    
    context = {
        'medications': medications,
        'recent_logs': recent_logs,
        'today_logs': today_logs,
        'daily_stats': {
            'total_scheduled': total_scheduled,
            'total_taken': total_taken,
            'total_missed': total_missed,
            'total_remaining': total_remaining,
        }
    }
    
    return render(request, 'journaling/medication_dashboard.html', context)


@login_required
def medication_add(request):
    """Add a new medication."""
    if request.method == 'POST':
        try:
            # Create medication from form data
            medication = Medication.objects.create(
                user=request.user,
                name=request.POST.get('name'),
                dosage=request.POST.get('dosage'),
                form=request.POST.get('form'),
                frequency=request.POST.get('frequency'),
                times=json.loads(request.POST.get('times', '[]')),
                days_of_week=json.loads(request.POST.get('days_of_week', '[]')) if request.POST.get('days_of_week') else None,
                instructions=request.POST.get('instructions', ''),
                prescriber_name=request.POST.get('prescriber_name', ''),
                prescription_date=request.POST.get('prescription_date') or None,
                start_date=request.POST.get('start_date'),
                end_date=request.POST.get('end_date') or None,
                is_active=request.POST.get('is_active') == 'on'
            )
            
            messages.success(request, f'Medication "{medication.name}" added successfully!')
            return redirect('journaling:medication_dashboard')
            
        except Exception as e:
            messages.error(request, f'Error adding medication: {str(e)}')
    
    context = {
        'forms': Medication.Form.choices,
        'frequencies': Medication.Frequency.choices,
    }
    
    return render(request, 'journaling/medication_add.html', context)


@login_required
def medication_edit(request, medication_id):
    """Edit an existing medication."""
    medication = get_object_or_404(Medication, id=medication_id, user=request.user)
    
    if request.method == 'POST':
        try:
            medication.name = request.POST.get('name')
            medication.dosage = request.POST.get('dosage')
            medication.form = request.POST.get('form')
            medication.frequency = request.POST.get('frequency')
            medication.times = json.loads(request.POST.get('times', '[]'))
            medication.days_of_week = json.loads(request.POST.get('days_of_week', '[]')) if request.POST.get('days_of_week') else None
            medication.instructions = request.POST.get('instructions', '')
            medication.prescriber_name = request.POST.get('prescriber_name', '')
            medication.prescription_date = request.POST.get('prescription_date') or None
            medication.start_date = request.POST.get('start_date')
            medication.end_date = request.POST.get('end_date') or None
            medication.is_active = request.POST.get('is_active') == 'on'
            medication.save()
            
            messages.success(request, f'Medication "{medication.name}" updated successfully!')
            return redirect('journaling:medication_dashboard')
            
        except Exception as e:
            messages.error(request, f'Error updating medication: {str(e)}')
    
    context = {
        'medication': medication,
        'forms': Medication.Form.choices,
        'frequencies': Medication.Frequency.choices,
    }
    
    return render(request, 'journaling/medication_edit.html', context)


@login_required
def medication_delete(request, medication_id):
    """Delete a medication."""
    medication = get_object_or_404(Medication, id=medication_id, user=request.user)
    
    if request.method == 'POST':
        medication_name = medication.name
        medication.delete()
        messages.success(request, f'Medication "{medication_name}" deleted successfully!')
        return redirect('journaling:medication_dashboard')
    
    context = {
        'medication': medication,
    }
    
    return render(request, 'journaling/medication_delete.html', context)


@login_required
def medication_detail(request, medication_id):
    """View medication details and logs."""
    medication = get_object_or_404(Medication, id=medication_id, user=request.user)
    
    # Get logs for this medication
    logs = MedicationLog.objects.filter(medication=medication).order_by('-actual_time')
    
    # Filter by log type
    log_type_filter = request.GET.get('log_type')
    if log_type_filter:
        logs = logs.filter(log_type=log_type_filter)
    
    # Pagination
    paginator = Paginator(logs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistics
    total_logs = logs.count()
    doses_taken = logs.filter(log_type='dose_taken').count()
    doses_missed = logs.filter(log_type='dose_missed').count()
    side_effects = logs.filter(log_type='side_effect').count()
    
    # Calculate adherence rate
    total_doses = doses_taken + doses_missed
    adherence_rate = (doses_taken / total_doses * 100) if total_doses > 0 else 0
    
    context = {
        'medication': medication,
        'page_obj': page_obj,
        'log_type_filter': log_type_filter,
        'total_logs': total_logs,
        'doses_taken': doses_taken,
        'doses_missed': doses_missed,
        'side_effects': side_effects,
        'adherence_rate': round(adherence_rate, 1),
        'log_types': MedicationLog.LogType.choices,
    }
    
    return render(request, 'journaling/medication_detail.html', context)


@login_required
def medication_log_dose(request, medication_id):
    """Log a dose taken for a medication."""
    medication = get_object_or_404(Medication, id=medication_id, user=request.user)
    
    if request.method == 'POST':
        try:
            log_type = request.POST.get('log_type', 'dose_taken')
            notes = request.POST.get('notes', '')
            custom_time = request.POST.get('custom_time')
            
            # Determine the actual time for logging
            if custom_time:
                try:
                    # Parse custom time (format: YYYY-MM-DDTHH:MM)
                    actual_time = timezone.datetime.fromisoformat(custom_time)
                except ValueError:
                    actual_time = timezone.now()
            else:
                actual_time = timezone.now()
            
            # Check if dose time is within scheduled time margin
            is_valid_time, scheduled_time = medication.is_dose_time_valid(actual_time)
            
            # Create log entry
            log = MedicationLog.objects.create(
                medication=medication,
                user=request.user,
                log_type=log_type,
                notes=notes,
                actual_time=actual_time,
                scheduled_time=scheduled_time
            )
            
            # Show appropriate message based on timing
            if log_type == 'dose_taken':
                if is_valid_time:
                    messages.success(request, f'Dose of "{medication.name}" logged successfully at the scheduled time!')
                else:
                    messages.warning(request, f'Dose of "{medication.name}" logged, but it was outside the scheduled time window (±15 minutes).')
            else:
                messages.success(request, f'Missed dose of "{medication.name}" logged successfully!')
            
            return redirect('journaling:medication_detail', medication_id=medication.id)
            
        except Exception as e:
            messages.error(request, f'Error logging dose: {str(e)}')
    
    # Get today's dose status and scheduled times
    dose_status = medication.get_today_dose_status()
    scheduled_times = dose_status['scheduled_times']
    
    # Convert scheduled times to JavaScript-friendly format
    scheduled_times_js = [time.isoformat() for time in scheduled_times]
    
    context = {
        'medication': medication,
        'dose_status': dose_status,
        'scheduled_times': scheduled_times,
        'scheduled_times_js': scheduled_times_js,
    }
    
    return render(request, 'journaling/medication_log_dose.html', context)


@login_required
def medication_log_side_effect(request, medication_id):
    """Log a side effect for a medication."""
    medication = get_object_or_404(Medication, id=medication_id, user=request.user)
    
    if request.method == 'POST':
        try:
            description = request.POST.get('description', '')
            severity = request.POST.get('severity')
            duration = request.POST.get('duration', '')
            notes = request.POST.get('notes', '')
            
            # Create side effect log
            log = MedicationLog.objects.create(
                medication=medication,
                user=request.user,
                log_type='side_effect',
                side_effect_description=description,
                side_effect_severity=int(severity) if severity else None,
                side_effect_duration=duration,
                notes=notes,
                actual_time=timezone.now()
            )
            
            messages.success(request, f'Side effect for "{medication.name}" logged successfully!')
            return redirect('journaling:medication_detail', medication_id=medication.id)
            
        except Exception as e:
            messages.error(request, f'Error logging side effect: {str(e)}')
    
    context = {
        'medication': medication,
    }
    
    return render(request, 'journaling/medication_log_side_effect.html', context)


@login_required
def medication_log_effectiveness(request, medication_id):
    """Log effectiveness rating for a medication."""
    medication = get_object_or_404(Medication, id=medication_id, user=request.user)
    
    if request.method == 'POST':
        try:
            rating = request.POST.get('rating')
            notes = request.POST.get('notes', '')
            
            # Create effectiveness log
            log = MedicationLog.objects.create(
                medication=medication,
                user=request.user,
                log_type='effectiveness',
                effectiveness_rating=int(rating) if rating else None,
                notes=notes,
                actual_time=timezone.now()
            )
            
            messages.success(request, f'Effectiveness rating for "{medication.name}" logged successfully!')
            return redirect('journaling:medication_detail', medication_id=medication.id)
            
        except Exception as e:
            messages.error(request, f'Error logging effectiveness: {str(e)}')
    
    context = {
        'medication': medication,
    }
    
    return render(request, 'journaling/medication_log_effectiveness.html', context)