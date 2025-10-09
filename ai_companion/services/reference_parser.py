"""
Reference Parser for AI Companion

Parses @-mentions from user messages and fetches referenced data
(journals, symptoms, medications, health data) with privacy checks.
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from django.utils import timezone
from django.contrib.auth import get_user_model

from journaling.models import JournalEntry, SymptomEntry, Medication
from authentication.models import Profile

User = get_user_model()
logger = logging.getLogger(__name__)


class ReferenceParser:
    """
    Service for parsing @-mentions and fetching referenced data.
    """
    
    # Supported @-mention patterns
    PATTERNS = {
        'journal_entry': r'@journal:([a-f0-9-]{36})',  # Specific journal entry ID
        'journal_all': r'@journal:all',
        'journal_recent': r'@journal:recent',
        'symptoms_all': r'@symptoms:all',
        'symptoms_recent': r'@symptoms:recent',
        'medications_all': r'@medications:all',
        'health_data': r'@health-data',
        'profile': r'@profile'
    }
    
    def __init__(self):
        self.compiled_patterns = {
            key: re.compile(pattern, re.IGNORECASE)
            for key, pattern in self.PATTERNS.items()
        }
    
    def parse_message(self, message: str, user: User) -> Dict[str, Any]:
        """
        Parse @-mentions from user message and fetch referenced data.
        
        Args:
            message: User message containing @-mentions
            user: User making the request
            
        Returns:
            Dict containing parsed references and fetched data
        """
        references = self._extract_references(message)
        fetched_data = self._fetch_referenced_data(references, user)
        
        return {
            'original_message': message,
            'references': references,
            'referenced_data': fetched_data,
            'has_references': len(references) > 0
        }
    
    def _extract_references(self, message: str) -> List[Dict[str, Any]]:
        """
        Extract @-mentions from message text.
        
        Args:
            message: Message text to parse
            
        Returns:
            List of reference dicts with type, pattern, and match info
        """
        references = []
        
        for ref_type, pattern in self.compiled_patterns.items():
            matches = pattern.finditer(message)
            for match in matches:
                reference = {
                    'type': ref_type,
                    'pattern': pattern.pattern,
                    'match_text': match.group(0),
                    'start': match.start(),
                    'end': match.end()
                }
                
                # Extract specific ID if applicable
                if ref_type == 'journal_entry' and match.groups():
                    reference['entry_id'] = match.group(1)
                
                references.append(reference)
        
        # Sort by position in message
        references.sort(key=lambda x: x['start'])
        
        return references
    
    def _fetch_referenced_data(
        self, 
        references: List[Dict[str, Any]], 
        user: User
    ) -> Dict[str, Any]:
        """
        Fetch data for all referenced items.
        
        Args:
            references: List of parsed references
            user: User making the request
            
        Returns:
            Dict containing fetched data organized by type
        """
        fetched_data = {
            'journals': [],
            'symptoms': [],
            'medications': [],
            'profile': None,
            'summary': {
                'total_references': len(references),
                'data_types': set(),
                'privacy_violations': []
            }
        }
        
        for ref in references:
            try:
                if ref['type'] == 'journal_entry':
                    data = self._fetch_journal_entry(ref['entry_id'], user)
                    if data:
                        fetched_data['journals'].append(data)
                        fetched_data['summary']['data_types'].add('journal')
                
                elif ref['type'] == 'journal_all':
                    data = self._fetch_all_journal_entries(user)
                    fetched_data['journals'].extend(data)
                    fetched_data['summary']['data_types'].add('journal')
                
                elif ref['type'] == 'journal_recent':
                    data = self._fetch_recent_journal_entries(user)
                    fetched_data['journals'].extend(data)
                    fetched_data['summary']['data_types'].add('journal')
                
                elif ref['type'] == 'symptoms_all':
                    data = self._fetch_all_symptom_entries(user)
                    fetched_data['symptoms'].extend(data)
                    fetched_data['summary']['data_types'].add('symptoms')
                
                elif ref['type'] == 'symptoms_recent':
                    data = self._fetch_recent_symptom_entries(user)
                    fetched_data['symptoms'].extend(data)
                    fetched_data['summary']['data_types'].add('symptoms')
                
                elif ref['type'] == 'medications_all':
                    data = self._fetch_all_medications(user)
                    fetched_data['medications'].extend(data)
                    fetched_data['summary']['data_types'].add('medications')
                
                elif ref['type'] in ['health_data', 'profile']:
                    if not fetched_data['profile']:  # Only fetch once
                        data = self._fetch_user_profile(user)
                        fetched_data['profile'] = data
                        fetched_data['summary']['data_types'].add('profile')
                
            except Exception as e:
                logger.error(f"Error fetching data for reference {ref['type']}: {e}")
                fetched_data['summary']['privacy_violations'].append({
                    'type': ref['type'],
                    'error': str(e)
                })
        
        # Convert set to list for JSON serialization
        fetched_data['summary']['data_types'] = list(fetched_data['summary']['data_types'])
        
        return fetched_data
    
    def _fetch_journal_entry(self, entry_id: str, user: User) -> Optional[Dict[str, Any]]:
        """Fetch specific journal entry by ID."""
        try:
            entry = JournalEntry.objects.get(id=entry_id, user=user)
            return self._format_journal_entry(entry)
        except JournalEntry.DoesNotExist:
            logger.warning(f"Journal entry {entry_id} not found for user {user.id}")
            return None
        except Exception as e:
            logger.error(f"Error fetching journal entry {entry_id}: {e}")
            return None
    
    def _fetch_all_journal_entries(self, user: User) -> List[Dict[str, Any]]:
        """Fetch all journal entries for user."""
        try:
            entries = JournalEntry.objects.filter(user=user).order_by('-entry_date', '-entry_time')[:50]  # Limit to 50 most recent
            return [self._format_journal_entry(entry) for entry in entries]
        except Exception as e:
            logger.error(f"Error fetching all journal entries for user {user.id}: {e}")
            return []
    
    def _fetch_recent_journal_entries(self, user: User) -> List[Dict[str, Any]]:
        """Fetch recent journal entries (last 7 days)."""
        try:
            seven_days_ago = timezone.now().date() - timedelta(days=7)
            entries = JournalEntry.objects.filter(
                user=user,
                entry_date__gte=seven_days_ago
            ).order_by('-entry_date', '-entry_time')
            return [self._format_journal_entry(entry) for entry in entries]
        except Exception as e:
            logger.error(f"Error fetching recent journal entries for user {user.id}: {e}")
            return []
    
    def _fetch_all_symptom_entries(self, user: User) -> List[Dict[str, Any]]:
        """Fetch all symptom entries for user."""
        try:
            entries = SymptomEntry.objects.filter(user=user).order_by('-entry_date', '-entry_time')[:50]  # Limit to 50 most recent
            return [self._format_symptom_entry(entry) for entry in entries]
        except Exception as e:
            logger.error(f"Error fetching all symptom entries for user {user.id}: {e}")
            return []
    
    def _fetch_recent_symptom_entries(self, user: User) -> List[Dict[str, Any]]:
        """Fetch recent symptom entries (last 7 days)."""
        try:
            seven_days_ago = timezone.now().date() - timedelta(days=7)
            entries = SymptomEntry.objects.filter(
                user=user,
                entry_date__gte=seven_days_ago
            ).order_by('-entry_date', '-entry_time')
            return [self._format_symptom_entry(entry) for entry in entries]
        except Exception as e:
            logger.error(f"Error fetching recent symptom entries for user {user.id}: {e}")
            return []
    
    def _fetch_all_medications(self, user: User) -> List[Dict[str, Any]]:
        """Fetch all medications for user."""
        try:
            medications = Medication.objects.filter(user=user, is_active=True)
            return [self._format_medication(med) for med in medications]
        except Exception as e:
            logger.error(f"Error fetching medications for user {user.id}: {e}")
            return []
    
    def _fetch_user_profile(self, user: User) -> Optional[Dict[str, Any]]:
        """Fetch user profile and health data."""
        try:
            profile = getattr(user, 'profile', None)
            if not profile:
                return None
            
            return {
                'user_id': str(user.id),
                'email': user.email,
                'role': user.role,
                'profile': {
                    'first_name': profile.first_name,
                    'last_name': profile.last_name,
                    'date_of_birth': profile.date_of_birth.isoformat() if profile.date_of_birth else None,
                    'ms_diagnosis_date': profile.ms_diagnosis_date.isoformat() if profile.ms_diagnosis_date else None,
                    'ms_type': profile.ms_type,
                    'current_medications': profile.current_medications,
                    'healthcare_provider': profile.healthcare_provider,
                    'language': profile.language,
                    'timezone': profile.timezone,
                    'daily_goals': profile.daily_goals,
                    'emergency_contact_name': profile.emergency_contact_name,
                    'emergency_contact_phone': profile.emergency_contact_phone,
                    'emergency_contact_relationship': profile.emergency_contact_relationship
                },
                'fetched_at': timezone.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Error fetching profile for user {user.id}: {e}")
            return None
    
    def _format_journal_entry(self, entry: JournalEntry) -> Dict[str, Any]:
        """Format journal entry for AI context."""
        return {
            'id': str(entry.id),
            'entry_date': entry.entry_date.isoformat(),
            'entry_time': entry.entry_time.isoformat(),
            'title': entry.title,
            'content': entry.content,
            'entry_type': entry.entry_type,
            'mood_level': entry.mood_level,
            'energy_level': entry.energy_level,
            'symptom_severity': entry.symptom_severity,
            'mobility_level': entry.mobility_level,
            'cognitive_fog': entry.cognitive_fog,
            'sleep_quality': entry.sleep_quality,
            'stress_level': entry.stress_level,
            'weather_impact': entry.weather_impact,
            'medication_effectiveness': entry.medication_effectiveness,
            'symptoms': entry.symptoms,
            'triggers': entry.triggers,
            'treatments': entry.treatments,
            'ai_summary': entry.ai_summary,
            'ai_sentiment': entry.ai_sentiment,
            'created_at': entry.created_at.isoformat()
        }
    
    def _format_symptom_entry(self, entry: SymptomEntry) -> Dict[str, Any]:
        """Format symptom entry for AI context."""
        return {
            'id': str(entry.id),
            'entry_date': entry.entry_date.isoformat(),
            'entry_time': entry.entry_time.isoformat(),
            'symptoms': entry.symptoms,
            'overall_severity': entry.overall_severity,
            'mobility_level': entry.mobility_level,
            'cognitive_fog': entry.cognitive_fog,
            'sleep_quality': entry.sleep_quality,
            'stress_level': entry.stress_level,
            'weather_impact': entry.weather_impact,
            'medication_effectiveness': entry.medication_effectiveness,
            'notes': entry.notes,
            'triggers': entry.triggers,
            'created_at': entry.created_at.isoformat()
        }
    
    def _format_medication(self, medication: Medication) -> Dict[str, Any]:
        """Format medication for AI context."""
        return {
            'id': str(medication.id),
            'name': medication.name,
            'dosage': medication.dosage,
            'form': medication.form,
            'frequency': medication.frequency,
            'times': medication.times,
            'instructions': medication.instructions,
            'prescriber_name': medication.prescriber_name,
            'start_date': medication.start_date.isoformat() if medication.start_date else None,
            'end_date': medication.end_date.isoformat() if medication.end_date else None,
            'is_active': medication.is_active,
            'created_at': medication.created_at.isoformat()
        }
    
    def get_supported_patterns(self) -> Dict[str, str]:
        """Get list of supported @-mention patterns."""
        return {
            'journal_entry': '@journal:entry-id - Specific journal entry',
            'journal_all': '@journal:all - All journal entries',
            'journal_recent': '@journal:recent - Recent journal entries (7 days)',
            'symptoms_all': '@symptoms:all - All symptom logs',
            'symptoms_recent': '@symptoms:recent - Recent symptom logs (7 days)',
            'medications_all': '@medications:all - All medications',
            'health_data': '@health-data - Profile health data',
            'profile': '@profile - User profile information'
        }
    
    def validate_references(self, message: str) -> Dict[str, Any]:
        """
        Validate @-mentions in message without fetching data.
        
        Args:
            message: Message to validate
            
        Returns:
            Dict with validation results
        """
        references = self._extract_references(message)
        
        return {
            'valid_references': len(references),
            'reference_types': list(set(ref['type'] for ref in references)),
            'has_references': len(references) > 0,
            'references': references
        }


# Global instance
reference_parser = ReferenceParser()
