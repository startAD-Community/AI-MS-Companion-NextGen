from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Profile, Consent, CaregiverLink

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
