"""
Audit Logging Models for Compliance

Implements comprehensive audit logging for MS Companion
to meet UAE Health Data Law and HIPAA requirements.
"""

from django.db import models
import uuid
from datetime import datetime


class AuditLog(models.Model):
    """
    Comprehensive audit logging for compliance and security.
    Tracks all user actions and system events.
    """
    
    class ActionType(models.TextChoices):
        # Authentication actions
        LOGIN = 'login', 'User Login'
        LOGOUT = 'logout', 'User Logout'
        PASSWORD_CHANGE = 'password_change', 'Password Change'
        EMAIL_VERIFICATION = 'email_verification', 'Email Verification'
        
        # Data access actions
        DATA_VIEW = 'data_view', 'Data View'
        DATA_CREATE = 'data_create', 'Data Create'
        DATA_UPDATE = 'data_update', 'Data Update'
        DATA_DELETE = 'data_delete', 'Data Delete'
        DATA_EXPORT = 'data_export', 'Data Export'
        
        # Consent actions
        CONSENT_GRANT = 'consent_grant', 'Consent Granted'
        CONSENT_REVOKE = 'consent_revoke', 'Consent Revoked'
        
        # System actions
        SYSTEM_ERROR = 'system_error', 'System Error'
        SECURITY_ALERT = 'security_alert', 'Security Alert'
        DATA_BREACH = 'data_breach', 'Data Breach'
    
    class Severity(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'
        CRITICAL = 'critical', 'Critical'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # User and session information
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )
    session_key = models.CharField(max_length=100, blank=True)
    
    # Action details
    action_type = models.CharField(max_length=50, choices=ActionType.choices)
    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.LOW
    )
    description = models.TextField()
    
    # Request information
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    request_method = models.CharField(max_length=10, blank=True)
    request_path = models.CharField(max_length=500, blank=True)
    
    # Data information
    affected_model = models.CharField(max_length=100, blank=True)
    affected_object_id = models.CharField(max_length=100, blank=True)
    old_values = models.JSONField(blank=True, null=True)
    new_values = models.JSONField(blank=True, null=True)
    
    # Additional metadata
    metadata = models.JSONField(blank=True, null=True)
    
    # Timestamps
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'audit_log'
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action_type', 'timestamp']),
            models.Index(fields=['severity', 'timestamp']),
            models.Index(fields=['ip_address', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.get_action_type_display()} - {self.user.email if self.user else 'System'} - {self.timestamp}"


class DataRetentionPolicy(models.Model):
    """
    Data retention policies for compliance with UAE Health Data Law and HIPAA.
    Manages data lifecycle and automatic cleanup.
    """
    
    class DataType(models.TextChoices):
        HEALTH_DATA = 'health_data', 'Health Data'
        PERSONAL_DATA = 'personal_data', 'Personal Data'
        AUDIT_LOGS = 'audit_logs', 'Audit Logs'
        SYSTEM_LOGS = 'system_logs', 'System Logs'
        CONSENT_RECORDS = 'consent_records', 'Consent Records'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Policy details
    data_type = models.CharField(max_length=50, choices=DataType.choices)
    retention_years = models.PositiveIntegerField(
        help_text="Number of years to retain data"
    )
    description = models.TextField()
    
    # Compliance requirements
    uae_health_law_compliant = models.BooleanField(default=True)
    hipaa_compliant = models.BooleanField(default=True)
    
    # Policy status
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'data_retention_policy'
        verbose_name = 'Data Retention Policy'
        verbose_name_plural = 'Data Retention Policies'
        unique_together = ['data_type', 'is_active']
    
    def __str__(self):
        return f"{self.get_data_type_display()} - {self.retention_years} years"
    
    @property
    def retention_days(self):
        """Return retention period in days."""
        return self.retention_years * 365



