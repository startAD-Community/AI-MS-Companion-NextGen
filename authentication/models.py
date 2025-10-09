"""
Authentication and User Management Models

Implements secure user authentication with profile management,
consent handling, and role-based access control for MS Companion.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from data_security.models import EncryptedTextField, EncryptedCharField
import uuid


class User(AbstractUser):
    """
    Custom User model with additional fields for MS Companion.
    Extends Django's AbstractUser with health-specific attributes.
    """
    
    # User roles for RBAC
    class Role(models.TextChoices):
        PATIENT = 'patient', 'Patient'
        CAREGIVER = 'caregiver', 'Caregiver'
        CLINICIAN = 'clinician', 'Clinician'
        ADMIN = 'admin', 'Administrator'
    
    # Primary key using UUID for better security
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Role-based access control
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PATIENT,
        help_text="User role determining access permissions"
    )
    
    # Email verification
    email_verified = models.BooleanField(default=False)
    email_verification_token = models.CharField(max_length=100, blank=True, null=True)
    email_verification_sent_at = models.DateTimeField(blank=True, null=True)
    
    # Account security
    last_password_change = models.DateTimeField(default=timezone.now)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    account_locked_until = models.DateTimeField(blank=True, null=True)
    
    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login_ip = models.GenericIPAddressField(blank=True, null=True)
    
    class Meta:
        db_table = 'auth_user'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return f"{self.email} ({self.get_role_display()})"
    
    @property
    def is_account_locked(self):
        """Check if account is currently locked due to failed login attempts."""
        if self.account_locked_until:
            return timezone.now() < self.account_locked_until
        return False


class Profile(models.Model):
    """
    Extended user profile with health-specific information.
    One-to-one relationship with User model.
    """
    
    # Language and localization
    class Language(models.TextChoices):
        ENGLISH = 'en', 'English'
        ARABIC = 'ar', 'Arabic'
    
    class Timezone(models.TextChoices):
        UTC = 'UTC', 'UTC'
        DUBAI = 'Asia/Dubai', 'Dubai (UAE)'
        LONDON = 'Europe/London', 'London'
        NEW_YORK = 'America/New_York', 'New York'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    
    # Personal information (encrypted for privacy)
    first_name = EncryptedCharField(max_length=100, blank=True)
    last_name = EncryptedCharField(max_length=100, blank=True)
    date_of_birth = models.DateField(blank=True, null=True)
    phone_number = EncryptedCharField(
        max_length=20,
        blank=True,
        validators=[RegexValidator(
            regex=r'^\+?1?\d{9,15}$',
            message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
        )]
    )
    
    # Health information (encrypted)
    ms_diagnosis_date = models.DateField(blank=True, null=True)
    ms_type = EncryptedCharField(
        max_length=50,
        blank=True,
        choices=[
            ('rrms', 'Relapsing-Remitting MS (RRMS)'),
            ('spms', 'Secondary Progressive MS (SPMS)'),
            ('ppms', 'Primary Progressive MS (PPMS)'),
            ('prms', 'Progressive Relapsing MS (PRMS)'),
        ]
    )
    current_medications = EncryptedTextField(blank=True)
    healthcare_provider = EncryptedCharField(max_length=200, blank=True)
    
    # Preferences
    language = models.CharField(
        max_length=2,
        choices=Language.choices,
        default=Language.ENGLISH
    )
    timezone = models.CharField(
        max_length=50,
        choices=Timezone.choices,
        default=Timezone.UTC
    )
    
    # Goals and preferences
    daily_goals = EncryptedTextField(blank=True, help_text="User's daily health goals")
    notification_preferences = models.JSONField(
        default=dict,
        help_text="User's notification preferences"
    )
    
    # Emergency contact (encrypted)
    emergency_contact_name = EncryptedCharField(max_length=100, blank=True)
    emergency_contact_phone = EncryptedCharField(max_length=20, blank=True)
    emergency_contact_relationship = EncryptedCharField(max_length=50, blank=True)
    
    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'user_profile'
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
    
    def __str__(self):
        return f"{self.user.email} Profile"
    
    @property
    def full_name(self):
        """Return the user's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.user.username


class Consent(models.Model):
    """
    User consent management for data processing and sharing.
    Tracks consent versions and revocation for compliance.
    """
    
    class ConsentType(models.TextChoices):
        DATA_PROCESSING = 'data_processing', 'Data Processing'
        AI_ANALYSIS = 'ai_analysis', 'AI Analysis'
        DATA_SHARING = 'data_sharing', 'Data Sharing'
        RESEARCH = 'research', 'Research Participation'
        CAREGIVER_ACCESS = 'caregiver_access', 'Caregiver Access'
    
    class ConsentStatus(models.TextChoices):
        GRANTED = 'granted', 'Granted'
        REVOKED = 'revoked', 'Revoked'
        PENDING = 'pending', 'Pending'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consents')
    
    # Consent details
    consent_type = models.CharField(max_length=50, choices=ConsentType.choices)
    status = models.CharField(
        max_length=20,
        choices=ConsentStatus.choices,
        default=ConsentStatus.PENDING
    )
    version = models.CharField(max_length=10, help_text="Consent form version")
    
    # Consent content
    consent_text = models.TextField(help_text="Full consent text presented to user")
    consent_summary = models.TextField(help_text="Brief summary of consent")
    
    # Timestamps
    granted_at = models.DateTimeField(blank=True, null=True)
    revoked_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    
    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True)
    
    class Meta:
        db_table = 'user_consent'
        verbose_name = 'User Consent'
        verbose_name_plural = 'User Consents'
        unique_together = ['user', 'consent_type', 'version']
    
    def __str__(self):
        return f"{self.user.email} - {self.get_consent_type_display()} v{self.version}"
    
    @property
    def is_active(self):
        """Check if consent is currently active."""
        if self.status != self.ConsentStatus.GRANTED:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True


class CaregiverLink(models.Model):
    """
    Links patients with their caregivers for data sharing.
    Implements consent-based access control.
    """
    
    class LinkStatus(models.TextChoices):
        PENDING = 'pending', 'Pending Approval'
        ACTIVE = 'active', 'Active'
        REVOKED = 'revoked', 'Revoked'
        EXPIRED = 'expired', 'Expired'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Patient and caregiver
    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='caregiver_links_as_patient'
    )
    caregiver = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='caregiver_links_as_caregiver'
    )
    
    # Link details
    status = models.CharField(
        max_length=20,
        choices=LinkStatus.choices,
        default=LinkStatus.PENDING
    )
    relationship = models.CharField(
        max_length=50,
        help_text="Relationship to patient (e.g., spouse, parent, child)"
    )
    
    # Access permissions
    can_view_journals = models.BooleanField(default=False)
    can_view_ai_chats = models.BooleanField(default=False)
    can_receive_notifications = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    caregiver_approved_at = models.DateTimeField(blank=True, null=True)
    patient_confirmed_at = models.DateTimeField(blank=True, null=True)
    revoked_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    
    # Audit fields
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_caregiver_links'
    )
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'caregiver_link'
        verbose_name = 'Caregiver Link'
        verbose_name_plural = 'Caregiver Links'
        unique_together = ['patient', 'caregiver']
    
    def __str__(self):
        return f"{self.caregiver.email} -> {self.patient.email} ({self.get_status_display()})"
    
    @property
    def is_active(self):
        """Check if the caregiver link is currently active."""
        if self.status != self.LinkStatus.ACTIVE:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True


class ClinicianLink(models.Model):
    """
    Links patients with their healthcare providers for data sharing.
    Implements consent-based access control for clinical relationships.
    """
    
    class LinkStatus(models.TextChoices):
        PENDING = 'pending', 'Pending Approval'
        ACTIVE = 'active', 'Active'
        REVOKED = 'revoked', 'Revoked'
        EXPIRED = 'expired', 'Expired'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Patient and clinician
    patient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='clinician_links_as_patient'
    )
    clinician = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='clinician_links_as_clinician'
    )
    
    # Link details
    status = models.CharField(
        max_length=20,
        choices=LinkStatus.choices,
        default=LinkStatus.PENDING
    )
    relationship = models.CharField(
        max_length=50,
        default='doctor',
        help_text="Clinical relationship (e.g., doctor, neurologist, specialist)"
    )
    
    # Access permissions
    can_view_journals = models.BooleanField(default=True)
    can_view_ai_chats = models.BooleanField(default=False)
    can_receive_notifications = models.BooleanField(default=True)
    can_prescribe_medications = models.BooleanField(default=True)
    can_view_medical_history = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    clinician_approved_at = models.DateTimeField(blank=True, null=True)
    patient_confirmed_at = models.DateTimeField(blank=True, null=True)
    revoked_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    
    # Audit fields
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_clinician_links'
    )
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'clinician_link'
        verbose_name = 'Clinician Link'
        verbose_name_plural = 'Clinician Links'
        unique_together = ['patient', 'clinician']
    
    def __str__(self):
        return f"{self.clinician.email} -> {self.patient.email} ({self.get_status_display()})"
    
    @property
    def is_active(self):
        """Check if the clinician link is currently active."""
        if self.status != self.LinkStatus.ACTIVE:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True


# Import caregiver models
from .caregiver_models import CaregiverAlert, CareAppointment, AppointmentParticipant, PatientStatusSnapshot

# Import alert service to register signals
from . import alert_service