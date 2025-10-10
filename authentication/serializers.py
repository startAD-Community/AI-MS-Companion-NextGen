"""
Authentication Serializers

Serializers for user authentication, profile management,
and consent handling in MS Companion.
"""

from rest_framework import serializers
from .models import User, Profile, Consent, CaregiverLink


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'role', 'email_verified',
            'created_at', 'updated_at', 'last_login'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_login']


class ProfileSerializer(serializers.ModelSerializer):
    """Serializer for Profile model."""
    
    class Meta:
        model = Profile
        fields = [
            'id', 'first_name', 'last_name', 'date_of_birth',
            'phone_number', 'ms_diagnosis_date', 'ms_type',
            'current_medications', 'healthcare_provider',
            'language', 'timezone', 'daily_goals',
            'notification_preferences', 'emergency_contact_name',
            'emergency_contact_phone', 'emergency_contact_relationship',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ConsentSerializer(serializers.ModelSerializer):
    """Serializer for Consent model."""
    
    class Meta:
        model = Consent
        fields = [
            'id', 'consent_type', 'status', 'version',
            'consent_text', 'consent_summary', 'granted_at',
            'revoked_at', 'expires_at', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class CaregiverLinkSerializer(serializers.ModelSerializer):
    """Serializer for CaregiverLink model."""
    
    caregiver_email = serializers.EmailField(source='caregiver.email', read_only=True)
    patient_email = serializers.EmailField(source='patient.email', read_only=True)
    
    class Meta:
        model = CaregiverLink
        fields = [
            'id', 'patient', 'caregiver', 'caregiver_email',
            'patient_email', 'status', 'relationship',
            'can_view_journals', 'can_view_ai_chats',
            'can_receive_notifications', 'created_at',
            'approved_at', 'revoked_at', 'expires_at'
        ]
        read_only_fields = ['id', 'created_at', 'approved_at', 'revoked_at']


class RegistrationSerializer(serializers.Serializer):
    """Serializer for user registration."""
    
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=12, write_only=True)
    role = serializers.ChoiceField(choices=User.Role.choices, default=User.Role.PATIENT)
    
    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already taken")
        return value
    
    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email already registered")
        return value


class LoginSerializer(serializers.Serializer):
    """Serializer for user login."""
    
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for password change."""
    
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(min_length=12, write_only=True)
    confirm_password = serializers.CharField(write_only=True)
    
    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError("Passwords don't match")
        return data



