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
from django.utils import timezone
from .models import JournalEntry, SymptomCategory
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
    
    # Average mood
    avg_mood = JournalEntry.objects.filter(
        user=request.user,
        mood_level__isnull=False
    ).aggregate(avg=Avg('mood_level'))['avg']
    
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
                # MS-specific fields
                mobility_level=int(request.POST.get('mobility_level')) if request.POST.get('mobility_level') else None,
                cognitive_fog=int(request.POST.get('cognitive_fog')) if request.POST.get('cognitive_fog') else None,
                sleep_quality=int(request.POST.get('sleep_quality')) if request.POST.get('sleep_quality') else None,
                stress_level=int(request.POST.get('stress_level')) if request.POST.get('stress_level') else None,
                weather_impact=int(request.POST.get('weather_impact')) if request.POST.get('weather_impact') else None,
                medication_effectiveness=int(request.POST.get('medication_effectiveness')) if request.POST.get('medication_effectiveness') else None,
            )
            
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
    """Symptom tracking view."""
    # Get recent entries with symptoms
    entries_with_symptoms = JournalEntry.objects.filter(
        user=request.user,
        symptom_severity__isnull=False
    ).order_by('-entry_date')[:10]
    
    # Get symptom categories
    symptom_categories = SymptomCategory.objects.filter(is_active=True)
    
    context = {
        'entries_with_symptoms': entries_with_symptoms,
        'symptom_categories': symptom_categories,
    }
    
    return render(request, 'journaling/symptoms.html', context)


@login_required
def analytics(request):
    """Analytics and insights view."""
    # Get user's journal entries
    entries = JournalEntry.objects.filter(user=request.user)
    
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
        count = entries.filter(symptom_severity=i).count()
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
    
    context = {
        'mood_data': mood_data,
        'symptom_data': symptom_data,
        'monthly_entries': monthly_entries,
        'total_entries': entries.count(),
    }
    
    return render(request, 'journaling/analytics.html', context)