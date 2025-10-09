from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Profile, Consent, CaregiverLink, PatientPrivacySettings
from .caregiver_models import CaregiverAlert, CareAppointment, AppointmentParticipant, PatientStatusSnapshot

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Custom User admin with role-based fields."""
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_active', 'date_joined')
    list_filter = ('role', 'is_active', 'is_staff', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    
    fieldsets = UserAdmin.fieldsets + (
        ('MS Companion Info', {
            'fields': ('role', 'phone_number', 'date_of_birth', 'emergency_contact')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('MS Companion Info', {
            'fields': ('role', 'phone_number', 'date_of_birth', 'emergency_contact')
        }),
    )

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """Profile admin for user health information."""
    list_display = ('user', 'ms_type', 'created_at')
    list_filter = ('ms_type', 'created_at')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('MS Information', {
            'fields': ('ms_type', 'diagnosis_date', 'current_medications', 'symptoms')
        }),
        ('Health Details', {
            'fields': ('allergies', 'medical_history', 'current_treatments'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

@admin.register(Consent)
class ConsentAdmin(admin.ModelAdmin):
    """Consent admin for data processing permissions."""
    list_display = ('user', 'consent_type', 'status', 'granted_at', 'expires_at')
    list_filter = ('consent_type', 'status', 'granted_at', 'expires_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('granted_at', 'revoked_at')
    
    fieldsets = (
        ('User & Consent', {
            'fields': ('user', 'consent_type', 'status')
        }),
        ('Details', {
            'fields': ('details', 'ip_address', 'user_agent'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('granted_at', 'expires_at', 'revoked_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(CaregiverLink)
class CaregiverLinkAdmin(admin.ModelAdmin):
    """CaregiverLink admin for patient-caregiver relationships."""
    list_display = ('caregiver', 'patient', 'relationship', 'status', 'created_at')
    list_filter = ('relationship', 'status', 'created_at')
    search_fields = ('caregiver__username', 'patient__username', 'caregiver__email', 'patient__email')
    readonly_fields = ('created_at', 'approved_at', 'revoked_at')
    
    fieldsets = (
        ('Relationship', {
            'fields': ('caregiver', 'patient', 'relationship')
        }),
        ('Status & Permissions', {
            'fields': ('status', 'can_view_journals', 'can_view_ai_chats', 'can_receive_notifications')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'approved_at', 'expires_at', 'revoked_at'),
            'classes': ('collapse',)
        }),
    )


# Caregiver Models Admin
@admin.register(CaregiverAlert)
class CaregiverAlertAdmin(admin.ModelAdmin):
    """Admin for caregiver alerts."""
    list_display = ('title', 'caregiver', 'patient', 'alert_type', 'severity', 'is_read', 'created_at')
    list_filter = ('alert_type', 'severity', 'is_read', 'acknowledged', 'created_at')
    search_fields = ('title', 'caregiver__username', 'caregiver__email', 'patient__username', 'patient__email')
    readonly_fields = ('created_at', 'updated_at', 'read_at', 'acknowledged_at')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Alert Details', {
            'fields': ('title', 'message', 'alert_type', 'severity')
        }),
        ('Users', {
            'fields': ('caregiver', 'patient')
        }),
        ('Related Objects', {
            'fields': ('journal_entry', 'symptom_entry', 'medication_log', 'appointment'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_read', 'read_at', 'acknowledged', 'acknowledged_at')
        }),
        ('Metadata', {
            'fields': ('metadata',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_read', 'mark_as_acknowledged']
    
    def mark_as_read(self, request, queryset):
        updated = queryset.update(is_read=True)
        self.message_user(request, f'{updated} alerts marked as read.')
    mark_as_read.short_description = "Mark selected alerts as read"
    
    def mark_as_acknowledged(self, request, queryset):
        updated = queryset.update(acknowledged=True)
        self.message_user(request, f'{updated} alerts marked as acknowledged.')
    mark_as_acknowledged.short_description = "Mark selected alerts as acknowledged"


@admin.register(CareAppointment)
class CareAppointmentAdmin(admin.ModelAdmin):
    """Admin for care appointments."""
    list_display = ('title', 'patient', 'caregiver', 'appointment_type', 'start_time', 'status', 'created_at')
    list_filter = ('appointment_type', 'status', 'is_virtual', 'start_time', 'created_at')
    search_fields = ('title', 'patient__username', 'patient__email', 'caregiver__username', 'caregiver__email')
    readonly_fields = ('created_at', 'updated_at', 'cancelled_at', 'completed_at')
    ordering = ('-start_time',)
    
    fieldsets = (
        ('Appointment Details', {
            'fields': ('title', 'description', 'appointment_type')
        }),
        ('Scheduling', {
            'fields': ('start_time', 'end_time', 'timezone')
        }),
        ('Location', {
            'fields': ('location', 'is_virtual', 'meeting_link')
        }),
        ('Users', {
            'fields': ('created_by', 'patient', 'caregiver')
        }),
        ('Status & Confirmations', {
            'fields': ('status', 'patient_confirmed', 'caregiver_confirmed')
        }),
        ('Reminders', {
            'fields': ('reminder_times', 'last_reminder_sent'),
            'classes': ('collapse',)
        }),
        ('Notes', {
            'fields': ('notes', 'preparation_notes'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'cancelled_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_confirmed', 'mark_as_cancelled', 'mark_as_completed']
    
    def mark_as_confirmed(self, request, queryset):
        updated = queryset.update(status='confirmed')
        self.message_user(request, f'{updated} appointments marked as confirmed.')
    mark_as_confirmed.short_description = "Mark selected appointments as confirmed"
    
    def mark_as_cancelled(self, request, queryset):
        updated = queryset.update(status='cancelled')
        self.message_user(request, f'{updated} appointments marked as cancelled.')
    mark_as_cancelled.short_description = "Mark selected appointments as cancelled"
    
    def mark_as_completed(self, request, queryset):
        updated = queryset.update(status='completed')
        self.message_user(request, f'{updated} appointments marked as completed.')
    mark_as_completed.short_description = "Mark selected appointments as completed"


@admin.register(AppointmentParticipant)
class AppointmentParticipantAdmin(admin.ModelAdmin):
    """Admin for appointment participants."""
    list_display = ('appointment', 'participant', 'rsvp_status', 'invited_at', 'rsvp_at')
    list_filter = ('rsvp_status', 'invited_at', 'rsvp_at')
    search_fields = ('appointment__title', 'participant__username', 'participant__email')
    readonly_fields = ('invited_at', 'rsvp_at')
    ordering = ('-invited_at',)
    
    fieldsets = (
        ('Appointment & Participant', {
            'fields': ('appointment', 'participant')
        }),
        ('RSVP Details', {
            'fields': ('rsvp_status', 'rsvp_notes', 'rsvp_at')
        }),
        ('Invitation', {
            'fields': ('invited_at', 'last_reminder_sent'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_accepted', 'mark_as_declined', 'mark_as_tentative']
    
    def mark_as_accepted(self, request, queryset):
        updated = queryset.update(rsvp_status='accepted')
        self.message_user(request, f'{updated} participants marked as accepted.')
    mark_as_accepted.short_description = "Mark selected participants as accepted"
    
    def mark_as_declined(self, request, queryset):
        updated = queryset.update(rsvp_status='declined')
        self.message_user(request, f'{updated} participants marked as declined.')
    mark_as_declined.short_description = "Mark selected participants as declined"
    
    def mark_as_tentative(self, request, queryset):
        updated = queryset.update(rsvp_status='tentative')
        self.message_user(request, f'{updated} participants marked as tentative.')
    mark_as_tentative.short_description = "Mark selected participants as tentative"


@admin.register(PatientStatusSnapshot)
class PatientStatusSnapshotAdmin(admin.ModelAdmin):
    """Admin for patient status snapshots."""
    list_display = ('patient', 'caregiver', 'snapshot_date', 'overall_health_score', 'medication_adherence_rate', 'created_at')
    list_filter = ('snapshot_date', 'created_at')
    search_fields = ('patient__username', 'patient__email', 'caregiver__username', 'caregiver__email')
    readonly_fields = ('created_at', 'overall_health_score')
    ordering = ('-snapshot_date', '-created_at')
    
    fieldsets = (
        ('Users', {
            'fields': ('patient', 'caregiver')
        }),
        ('Health Metrics', {
            'fields': ('mood_level', 'energy_level', 'overall_symptom_severity')
        }),
        ('Medication Adherence', {
            'fields': ('medication_adherence_rate', 'missed_doses_today')
        }),
        ('Activity Indicators', {
            'fields': ('last_journal_entry', 'last_symptom_log', 'last_medication_log'),
            'classes': ('collapse',)
        }),
        ('Status Summary', {
            'fields': ('status_summary', 'concerns'),
            'classes': ('collapse',)
        }),
        ('Health Score', {
            'fields': ('overall_health_score',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('snapshot_date', 'created_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('patient', 'caregiver')


@admin.register(PatientPrivacySettings)
class PatientPrivacySettingsAdmin(admin.ModelAdmin):
    list_display = ('patient', 'privacy_level', 'share_journal_entries', 'share_symptom_logs', 'share_medication_data', 'updated_at')
    list_filter = ('privacy_level', 'share_journal_entries', 'share_symptom_logs', 'share_medication_data', 'share_mood_energy', 'share_ai_chats', 'updated_at')
    search_fields = ('patient__username', 'patient__email', 'patient__first_name', 'patient__last_name')
    readonly_fields = ('created_at', 'updated_at', 'last_reviewed_at')
    ordering = ('-updated_at',)
    
    fieldsets = (
        ('Patient Information', {
            'fields': ('patient', 'privacy_level')
        }),
        ('Data Sharing Permissions', {
            'fields': ('share_journal_entries', 'share_symptom_logs', 'share_medication_data', 'share_mood_energy', 'share_ai_chats', 'share_appointment_data')
        }),
        ('Alert Preferences', {
            'fields': ('allow_health_alerts', 'allow_medication_reminders', 'allow_emergency_alerts')
        }),
        ('Data Retention', {
            'fields': ('data_retention_days',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'last_reviewed_at'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('patient')
