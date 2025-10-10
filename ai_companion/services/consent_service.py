"""
Consent Service for AI Companion

Manages user consent for data access, privacy compliance,
and audit logging for AI interactions.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class ConsentService:
    """
    Consent service for managing user data access permissions.
    
    This service provides:
    - Consent validation for data access
    - Privacy compliance checks
    - Audit logging for AI interactions
    - GDPR/HIPAA compliance support
    - Data access tracking
    """
    
    def __init__(self):
        self.consent_types = {
            'journal_access': 'Access to journal entries',
            'symptom_access': 'Access to symptom logs',
            'medication_access': 'Access to medication information',
            'profile_access': 'Access to profile data',
            'ai_analysis': 'AI analysis of personal data',
            'data_sharing': 'Sharing data with healthcare providers',
            'research_participation': 'Participation in research studies'
        }
        
        self.data_categories = {
            'health_data': ['journal_entries', 'symptom_logs', 'medication_info'],
            'personal_data': ['profile_info', 'contact_info', 'demographics'],
            'sensitive_data': ['mental_health', 'family_history', 'genetic_info']
        }
    
    def validate_consent(
        self, 
        user_id: str, 
        data_type: str, 
        access_purpose: str = 'ai_analysis'
    ) -> Dict[str, Any]:
        """
        Validate user consent for data access.
        
        Args:
            user_id: User ID
            data_type: Type of data being accessed
            access_purpose: Purpose of data access
            
        Returns:
            Consent validation result
        """
        try:
            # Get user consent preferences
            consent_preferences = self.get_user_consent_preferences(user_id)
            
            # Check if consent is required for this data type
            requires_consent = self._requires_consent(data_type, access_purpose)
            
            if not requires_consent:
                return {
                    'consent_given': True,
                    'consent_type': 'not_required',
                    'message': 'No consent required for this data access'
                }
            
            # Check if user has given consent
            consent_given = self._check_consent_given(consent_preferences, data_type, access_purpose)
            
            if consent_given:
                # Log the data access
                self._log_data_access(user_id, data_type, access_purpose, 'granted')
                
                return {
                    'consent_given': True,
                    'consent_type': 'explicit',
                    'message': 'Consent granted for data access'
                }
            else:
                # Log the denied access
                self._log_data_access(user_id, data_type, access_purpose, 'denied')
                
                return {
                    'consent_given': False,
                    'consent_type': 'explicit',
                    'message': 'Consent required for data access',
                    'consent_required': True
                }
                
        except Exception as e:
            logger.error(f"Error validating consent: {e}")
            return {
                'consent_given': False,
                'consent_type': 'error',
                'message': 'Error validating consent',
                'error': str(e)
            }
    
    def get_user_consent_preferences(self, user_id: str) -> Dict[str, Any]:
        """Get user's consent preferences."""
        try:
            # In a real implementation, this would query the database
            # For now, return default preferences
            cache_key = f"consent_preferences:{user_id}"
            preferences = cache.get(cache_key)
            
            if preferences is None:
                # Default consent preferences
                preferences = {
                    'journal_access': True,
                    'symptom_access': True,
                    'medication_access': True,
                    'profile_access': True,
                    'ai_analysis': True,
                    'data_sharing': False,
                    'research_participation': False,
                    'last_updated': datetime.now().isoformat()
                }
                cache.set(cache_key, preferences, 3600)  # Cache for 1 hour
            
            return preferences
            
        except Exception as e:
            logger.error(f"Error getting consent preferences: {e}")
            return {}
    
    def update_consent_preferences(
        self, 
        user_id: str, 
        preferences: Dict[str, bool]
    ) -> bool:
        """Update user's consent preferences."""
        try:
            # Validate preferences
            valid_preferences = {}
            for key, value in preferences.items():
                if key in self.consent_types and isinstance(value, bool):
                    valid_preferences[key] = value
            
            # Add timestamp
            valid_preferences['last_updated'] = datetime.now().isoformat()
            
            # Save to cache (in real implementation, save to database)
            cache_key = f"consent_preferences:{user_id}"
            cache.set(cache_key, valid_preferences, 3600)
            
            # Log consent update
            self._log_consent_update(user_id, valid_preferences)
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating consent preferences: {e}")
            return False
    
    def _requires_consent(self, data_type: str, access_purpose: str) -> bool:
        """Check if consent is required for data access."""
        # Always require consent for sensitive data
        if data_type in self.data_categories['sensitive_data']:
            return True
        
        # Require consent for AI analysis
        if access_purpose == 'ai_analysis':
            return True
        
        # Require consent for data sharing
        if access_purpose == 'data_sharing':
            return True
        
        return False
    
    def _check_consent_given(
        self, 
        preferences: Dict[str, Any], 
        data_type: str, 
        access_purpose: str
    ) -> bool:
        """Check if user has given consent for specific data access."""
        # Check specific consent type
        if data_type in preferences:
            return preferences[data_type]
        
        # Check access purpose consent
        if access_purpose in preferences:
            return preferences[access_purpose]
        
        # Default to no consent
        return False
    
    def _log_data_access(
        self, 
        user_id: str, 
        data_type: str, 
        access_purpose: str, 
        result: str
    ) -> None:
        """Log data access for audit purposes."""
        try:
            access_log = {
                'user_id': user_id,
                'data_type': data_type,
                'access_purpose': access_purpose,
                'result': result,
                'timestamp': datetime.now().isoformat(),
                'ip_address': 'unknown',  # Would be passed from request
                'user_agent': 'unknown'   # Would be passed from request
            }
            
            # In a real implementation, this would be saved to a database
            logger.info(f"Data access logged: {access_log}")
            
        except Exception as e:
            logger.error(f"Error logging data access: {e}")
    
    def _log_consent_update(self, user_id: str, preferences: Dict[str, Any]) -> None:
        """Log consent preference updates."""
        try:
            update_log = {
                'user_id': user_id,
                'preferences': preferences,
                'timestamp': datetime.now().isoformat()
            }
            
            # In a real implementation, this would be saved to a database
            logger.info(f"Consent update logged: {update_log}")
            
        except Exception as e:
            logger.error(f"Error logging consent update: {e}")
    
    def get_consent_summary(self, user_id: str) -> Dict[str, Any]:
        """Get summary of user's consent status."""
        try:
            preferences = self.get_user_consent_preferences(user_id)
            
            return {
                'user_id': user_id,
                'consent_status': {
                    'ai_analysis': preferences.get('ai_analysis', False),
                    'data_sharing': preferences.get('data_sharing', False),
                    'research_participation': preferences.get('research_participation', False)
                },
                'data_access': {
                    'journal_access': preferences.get('journal_access', False),
                    'symptom_access': preferences.get('symptom_access', False),
                    'medication_access': preferences.get('medication_access', False),
                    'profile_access': preferences.get('profile_access', False)
                },
                'last_updated': preferences.get('last_updated', 'Never'),
                'compliance_status': self._check_compliance_status(preferences)
            }
            
        except Exception as e:
            logger.error(f"Error getting consent summary: {e}")
            return {}
    
    def _check_compliance_status(self, preferences: Dict[str, Any]) -> str:
        """Check GDPR/HIPAA compliance status."""
        try:
            # Check if user has given explicit consent for AI analysis
            if not preferences.get('ai_analysis', False):
                return 'non_compliant'
            
            # Check if user has been informed about data usage
            if not preferences.get('last_updated'):
                return 'incomplete'
            
            # Check if consent is recent (within 1 year)
            last_updated = datetime.fromisoformat(preferences.get('last_updated', '1970-01-01T00:00:00'))
            if datetime.now() - last_updated > timedelta(days=365):
                return 'expired'
            
            return 'compliant'
            
        except Exception as e:
            logger.error(f"Error checking compliance status: {e}")
            return 'unknown'
    
    def request_consent(
        self, 
        user_id: str, 
        data_types: List[str], 
        access_purpose: str = 'ai_analysis'
    ) -> Dict[str, Any]:
        """Request consent from user for data access."""
        try:
            consent_request = {
                'user_id': user_id,
                'data_types': data_types,
                'access_purpose': access_purpose,
                'consent_types': [self.consent_types.get(dt, dt) for dt in data_types],
                'request_timestamp': datetime.now().isoformat(),
                'expires_at': (datetime.now() + timedelta(days=30)).isoformat()
            }
            
            # In a real implementation, this would trigger a consent request UI
            logger.info(f"Consent request created: {consent_request}")
            
            return {
                'consent_request_id': f"req_{user_id}_{int(datetime.now().timestamp())}",
                'consent_request': consent_request,
                'message': 'Consent request created successfully'
            }
            
        except Exception as e:
            logger.error(f"Error creating consent request: {e}")
            return {
                'error': str(e),
                'message': 'Failed to create consent request'
            }
    
    def revoke_consent(self, user_id: str, data_types: List[str] = None) -> bool:
        """Revoke user consent for data access."""
        try:
            preferences = self.get_user_consent_preferences(user_id)
            
            if data_types is None:
                # Revoke all consent
                for key in self.consent_types.keys():
                    preferences[key] = False
            else:
                # Revoke specific consent types
                for data_type in data_types:
                    if data_type in preferences:
                        preferences[data_type] = False
            
            # Update preferences
            preferences['last_updated'] = datetime.now().isoformat()
            
            # Save updated preferences
            cache_key = f"consent_preferences:{user_id}"
            cache.set(cache_key, preferences, 3600)
            
            # Log consent revocation
            self._log_consent_update(user_id, preferences)
            
            return True
            
        except Exception as e:
            logger.error(f"Error revoking consent: {e}")
            return False
    
    def get_audit_log(self, user_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get audit log for user data access."""
        try:
            # In a real implementation, this would query the database
            # For now, return empty list
            return []
            
        except Exception as e:
            logger.error(f"Error getting audit log: {e}")
            return []
    
    def export_user_data(self, user_id: str) -> Dict[str, Any]:
        """Export user data for GDPR compliance."""
        try:
            preferences = self.get_user_consent_preferences(user_id)
            audit_log = self.get_audit_log(user_id)
            
            return {
                'user_id': user_id,
                'consent_preferences': preferences,
                'audit_log': audit_log,
                'export_timestamp': datetime.now().isoformat(),
                'data_categories': self.data_categories
            }
            
        except Exception as e:
            logger.error(f"Error exporting user data: {e}")
            return {}
    
    def delete_user_data(self, user_id: str) -> bool:
        """Delete user data for GDPR compliance."""
        try:
            # Delete consent preferences
            cache_key = f"consent_preferences:{user_id}"
            cache.delete(cache_key)
            
            # In a real implementation, this would delete from database
            logger.info(f"User data deleted for user: {user_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error deleting user data: {e}")
            return False


# Global instance
consent_service = ConsentService()
