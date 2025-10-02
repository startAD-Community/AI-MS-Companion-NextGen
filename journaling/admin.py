from django.contrib import admin
from .models import JournalEntry, SymptomCategory, SymptomEntry, ReminderSetting, JournalShareLink

@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    """Journal entry admin for patient journaling."""
    list_display = ('user', 'title', 'entry_type', 'include_symptoms', 'created_at')
    list_filter = ('entry_type', 'include_symptoms', 'created_at')
    search_fields = ('user__username', 'title')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Entry Details', {
            'fields': ('user', 'title', 'content', 'entry_type')
        }),
        ('Health Context', {
            'fields': ('mood_level', 'energy_level', 'symptom_severity', 'symptoms'),
            'classes': ('collapse',)
        }),
        ('Symptom Integration', {
            'fields': ('include_symptoms', 'linked_symptom_entry'),
            'classes': ('collapse',)
        }),
        ('MS-Specific Tracking', {
            'fields': ('mobility_level', 'cognitive_fog', 'sleep_quality', 'stress_level', 'weather_impact', 'medication_effectiveness'),
            'classes': ('collapse',)
        }),
        ('Voice Recording', {
            'fields': ('audio_file', 'audio_duration', 'transcription'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

@admin.register(SymptomEntry)
class SymptomEntryAdmin(admin.ModelAdmin):
    """Symptom entry admin for dedicated symptom tracking."""
    list_display = ('user', 'overall_severity', 'entry_date', 'journal_entry', 'created_at')
    list_filter = ('overall_severity', 'entry_date', 'created_at')
    search_fields = ('user__username', 'notes')
    readonly_fields = ('created_at',)
    date_hierarchy = 'entry_date'
    
    fieldsets = (
        ('Entry Details', {
            'fields': ('user', 'journal_entry', 'symptoms', 'overall_severity', 'notes')
        }),
        ('MS-Specific Tracking', {
            'fields': ('mobility_level', 'cognitive_fog', 'sleep_quality', 'stress_level', 'weather_impact', 'medication_effectiveness'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('entry_date', 'entry_time', 'created_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(SymptomCategory)
class SymptomCategoryAdmin(admin.ModelAdmin):
    """Symptom category admin for symptom classification."""
    list_display = ('name', 'description', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'description')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Category Details', {
            'fields': ('name', 'description', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

@admin.register(ReminderSetting)
class ReminderSettingAdmin(admin.ModelAdmin):
    """Reminder setting admin for user notification preferences."""
    list_display = ('user', 'reminder_type', 'is_active', 'created_at')
    list_filter = ('reminder_type', 'is_active', 'created_at')
    search_fields = ('user__username', 'reminder_type')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Reminder Details', {
            'fields': ('user', 'reminder_type', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

@admin.register(JournalShareLink)
class JournalShareLinkAdmin(admin.ModelAdmin):
    """Journal share link admin for sharing journal entries."""
    list_display = ('user', 'share_type', 'is_active', 'expires_at', 'created_at')
    list_filter = ('share_type', 'is_active', 'expires_at', 'created_at')
    search_fields = ('user__username', 'recipient_email', 'recipient_name')
    readonly_fields = ('created_at', 'access_token')
    
    fieldsets = (
        ('Share Details', {
            'fields': ('user', 'share_type', 'recipient_email', 'recipient_name', 'is_active', 'expires_at')
        }),
        ('Security', {
            'fields': ('access_token', 'password', 'max_views', 'view_count'),
            'classes': ('collapse',)
        }),
        ('Shared Content', {
            'fields': ('journal_entries',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_accessed'),
            'classes': ('collapse',)
        }),
    )
