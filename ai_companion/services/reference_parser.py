"""
Reference Parser for AI Companion

Parses @-mentions from user messages and fetches referenced data
(journals, symptoms, medications, health data) with privacy checks,
date range support, and data summarization.
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db.models import Q, Avg, Count

from journaling.models import JournalEntry, SymptomEntry, Medication
from authentication.models import Profile
from ai_companion.models import AIContextPreferences

User = get_user_model()
logger = logging.getLogger(__name__)


class ReferenceParser:
    """
    Service for parsing @-mentions and fetching referenced data.
    """
    
    # Supported @-mention patterns with date range support
    PATTERNS = {
        'journal_entry': r'@journal:([a-f0-9-]{36})',  # Specific journal entry ID
        'journal_all': r'@journal:all',
        'journal_recent': r'@journal:recent',
        'journal_last7days': r'@journal:last7days',
        'journal_last30days': r'@journal:last30days',
        'journal_thismonth': r'@journal:thismonth',
        'journal_lastmonth': r'@journal:lastmonth',
        'symptoms_all': r'@symptoms:all',
        'symptoms_recent': r'@symptoms:recent',
        'symptoms_last7days': r'@symptoms:last7days',
        'symptoms_last30days': r'@symptoms:last30days',
        'symptoms_thismonth': r'@symptoms:thismonth',
        'medications_all': r'@medications:all',
        'medications_current': r'@medications:current',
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
        Parse @-mentions from user message and fetch referenced data with privacy checks.
        
        Args:
            message: User message containing @-mentions
            user: User making the request (can be None for testing)
            
        Returns:
            Dict containing parsed references and fetched data
        """
        # Check user's privacy preferences
        if user is None:
            return {
                'original_message': message,
                'references': [],
                'referenced_data': {},
                'has_references': False,
                'privacy_error': 'No user provided for privacy check'
            }
        
        privacy_check = self._check_privacy_permissions(user)
        if not privacy_check['allowed']:
            return {
                'original_message': message,
                'references': [],
                'referenced_data': {},
                'has_references': False,
                'privacy_error': privacy_check['message']
            }
        
        references = self._extract_references(message)
        fetched_data = self._fetch_referenced_data(references, user, privacy_check['preferences'])
        
        return {
            'original_message': message,
            'references': references,
            'referenced_data': fetched_data,
            'has_references': len(references) > 0,
            'privacy_settings': privacy_check['preferences'].get_enabled_access_types()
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
    
    def _check_privacy_permissions(self, user: User) -> Dict[str, Any]:
        """
        Check user's privacy preferences for data access.
        
        Args:
            user: User to check permissions for
            
        Returns:
            Dict with permission check results
        """
        try:
            preferences, created = AIContextPreferences.objects.get_or_create(
                user=user,
                defaults={
                    'journal_access_enabled': False,
                    'symptoms_access_enabled': False,
                    'medications_access_enabled': False,
                    'profile_access_enabled': True
                }
            )
            
            return {
                'allowed': True,
                'preferences': preferences,
                'message': None
            }
        except Exception as e:
            logger.error(f"Error checking privacy permissions for user {user.id}: {e}")
            return {
                'allowed': False,
                'preferences': None,
                'message': "Unable to verify data access permissions"
            }
    
    def _fetch_referenced_data(
        self, 
        references: List[Dict[str, Any]], 
        user: User,
        preferences: AIContextPreferences
    ) -> Dict[str, Any]:
        """
        Fetch data for all referenced items with privacy checks and summarization.
        
        Args:
            references: List of parsed references
            user: User making the request
            preferences: User's privacy preferences
            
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
                'privacy_violations': [],
                'summarized': False
            }
        }
        
        for ref in references:
            try:
                # Check if user has permission for this data type
                if not self._has_permission_for_reference(ref['type'], preferences):
                    fetched_data['summary']['privacy_violations'].append({
                        'type': ref['type'],
                        'error': f"Access not enabled for {ref['type']}"
                    })
                    continue
                
                if ref['type'] == 'journal_entry':
                    data = self._fetch_journal_entry(ref['entry_id'], user)
                    if data:
                        fetched_data['journals'].append(data)
                        fetched_data['summary']['data_types'].add('journal')
                
                elif ref['type'] in ['journal_all', 'journal_recent', 'journal_last7days', 'journal_last30days', 'journal_thismonth', 'journal_lastmonth']:
                    data = self._fetch_journal_entries_by_range(ref['type'], user, preferences)
                    fetched_data['journals'].extend(data)
                    fetched_data['summary']['data_types'].add('journal')
                
                elif ref['type'] in ['symptoms_all', 'symptoms_recent', 'symptoms_last7days', 'symptoms_last30days', 'symptoms_thismonth']:
                    data = self._fetch_symptom_entries_by_range(ref['type'], user, preferences)
                    fetched_data['symptoms'].extend(data)
                    fetched_data['summary']['data_types'].add('symptoms')
                
                elif ref['type'] in ['medications_all', 'medications_current']:
                    data = self._fetch_medications_by_type(ref['type'], user, preferences)
                    fetched_data['medications'].extend(data)
                    fetched_data['summary']['data_types'].add('medications')
                
                elif ref['type'] in ['health_data', 'profile']:
                    if not fetched_data['profile']:  # Only fetch once
                        data = self._fetch_user_profile(user, preferences)
                        fetched_data['profile'] = data
                        fetched_data['summary']['data_types'].add('profile')
                
            except Exception as e:
                logger.error(f"Error fetching data for reference {ref['type']}: {e}")
                fetched_data['summary']['privacy_violations'].append({
                    'type': ref['type'],
                    'error': str(e)
                })
        
        # Summarize large datasets if enabled
        if preferences.auto_summarize_data:
            fetched_data = self._summarize_large_datasets(fetched_data, preferences)
        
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
    
    def _has_permission_for_reference(self, ref_type: str, preferences: AIContextPreferences) -> bool:
        """Check if user has permission for specific reference type."""
        if ref_type.startswith('journal'):
            return preferences.journal_access_enabled
        elif ref_type.startswith('symptoms'):
            return preferences.symptoms_access_enabled
        elif ref_type.startswith('medications'):
            return preferences.medications_access_enabled
        elif ref_type in ['health_data', 'profile']:
            return preferences.profile_access_enabled
        return False
    
    def _get_date_range(self, range_type: str) -> Tuple[datetime.date, datetime.date]:
        """Get date range for different range types."""
        now = timezone.now().date()
        
        if range_type.endswith('last7days'):
            return now - timedelta(days=7), now
        elif range_type.endswith('last30days'):
            return now - timedelta(days=30), now
        elif range_type.endswith('thismonth'):
            return now.replace(day=1), now
        elif range_type.endswith('lastmonth'):
            first_this_month = now.replace(day=1)
            last_month = first_this_month - timedelta(days=1)
            first_last_month = last_month.replace(day=1)
            return first_last_month, last_month
        else:
            # Default to recent (7 days)
            return now - timedelta(days=7), now
    
    def _fetch_journal_entries_by_range(self, range_type: str, user: User, preferences: AIContextPreferences) -> List[Dict[str, Any]]:
        """Fetch journal entries by date range."""
        try:
            if range_type == 'journal_all':
                # For @journal:all, fetch ALL journal entries regardless of retention days
                entries = JournalEntry.objects.filter(user=user).order_by('-entry_date', '-entry_time')
            else:
                start_date, end_date = self._get_date_range(range_type)
                entries = JournalEntry.objects.filter(
                    user=user,
                    entry_date__gte=start_date,
                    entry_date__lte=end_date
                ).order_by('-entry_date', '-entry_time')
            
            return [self._format_journal_entry(entry, preferences) for entry in entries]
        except Exception as e:
            logger.error(f"Error fetching journal entries by range {range_type} for user {user.id}: {e}")
            return []
    
    def _fetch_symptom_entries_by_range(self, range_type: str, user: User, preferences: AIContextPreferences) -> List[Dict[str, Any]]:
        """Fetch symptom entries by date range."""
        try:
            if range_type == 'symptoms_all':
                # For @symptoms:all, fetch ALL symptoms regardless of retention days
                entries = SymptomEntry.objects.filter(user=user).order_by('-entry_date', '-entry_time')
            else:
                start_date, end_date = self._get_date_range(range_type)
                entries = SymptomEntry.objects.filter(
                    user=user,
                    entry_date__gte=start_date,
                    entry_date__lte=end_date
                ).order_by('-entry_date', '-entry_time')
            
            return [self._format_symptom_entry(entry, preferences) for entry in entries]
        except Exception as e:
            logger.error(f"Error fetching symptom entries by range {range_type} for user {user.id}: {e}")
            return []
    
    def _fetch_medications_by_type(self, med_type: str, user: User, preferences: AIContextPreferences) -> List[Dict[str, Any]]:
        """Fetch medications by type."""
        try:
            if med_type == 'medications_current':
                medications = Medication.objects.filter(user=user, is_active=True)
            else:  # medications_all
                medications = Medication.objects.filter(user=user)
            
            return [self._format_medication(med, preferences) for med in medications]
        except Exception as e:
            logger.error(f"Error fetching medications by type {med_type} for user {user.id}: {e}")
            return []
    
    def _summarize_large_datasets(self, fetched_data: Dict[str, Any], preferences: AIContextPreferences) -> Dict[str, Any]:
        """Summarize large datasets to reduce context size."""
        try:
            # Summarize journals if more than 10 entries
            if len(fetched_data['journals']) > 10:
                fetched_data['journals'] = self._summarize_journal_entries(fetched_data['journals'], preferences)
                fetched_data['summary']['summarized'] = True
            
            # Summarize symptoms if more than 10 entries
            if len(fetched_data['symptoms']) > 10:
                fetched_data['symptoms'] = self._summarize_symptom_entries(fetched_data['symptoms'], preferences)
                fetched_data['summary']['summarized'] = True
            
            return fetched_data
        except Exception as e:
            logger.error(f"Error summarizing datasets: {e}")
            return fetched_data
    
    def _summarize_journal_entries(self, entries: List[Dict[str, Any]], preferences: AIContextPreferences) -> List[Dict[str, Any]]:
        """Create summary of journal entries."""
        if not entries:
            return []
        
        # Calculate averages
        mood_levels = [e.get('mood_level') for e in entries if e.get('mood_level')]
        energy_levels = [e.get('energy_level') for e in entries if e.get('energy_level')]
        
        summary = {
            'type': 'journal_summary',
            'total_entries': len(entries),
            'date_range': {
                'start': min(e.get('entry_date', '') for e in entries),
                'end': max(e.get('entry_date', '') for e in entries)
            },
            'average_mood': sum(mood_levels) / len(mood_levels) if mood_levels else None,
            'average_energy': sum(energy_levels) / len(energy_levels) if energy_levels else None,
            'recent_entries': entries[:5] if preferences.include_metadata else []
        }
        
        return [summary]
    
    def _summarize_symptom_entries(self, entries: List[Dict[str, Any]], preferences: AIContextPreferences) -> List[Dict[str, Any]]:
        """Create summary of symptom entries."""
        if not entries:
            return []
        
        # Calculate averages
        severities = [e.get('overall_severity') for e in entries if e.get('overall_severity')]
        
        summary = {
            'type': 'symptom_summary',
            'total_entries': len(entries),
            'date_range': {
                'start': min(e.get('entry_date', '') for e in entries),
                'end': max(e.get('entry_date', '') for e in entries)
            },
            'average_severity': sum(severities) / len(severities) if severities else None,
            'recent_entries': entries[:5] if preferences.include_metadata else []
        }
        
        return [summary]
    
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
    
    def _fetch_user_profile(self, user: User, preferences: Optional[AIContextPreferences] = None) -> Optional[Dict[str, Any]]:
        """Fetch user profile and health data."""
        try:
            profile = getattr(user, 'profile', None)
            if not profile:
                return None
            
            formatted = {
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
                }
            }
            
            if preferences and preferences.include_metadata:
                formatted['fetched_at'] = timezone.now().isoformat()
            
            return formatted
        except Exception as e:
            logger.error(f"Error fetching profile for user {user.id}: {e}")
            return None
    
    def _format_journal_entry(self, entry: JournalEntry, preferences: Optional[AIContextPreferences] = None) -> Dict[str, Any]:
        """Format journal entry for AI context."""
        formatted = {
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
            'ai_sentiment': entry.ai_sentiment
        }
        
        if preferences and preferences.include_metadata:
            formatted['created_at'] = entry.created_at.isoformat()
        
        return formatted
    
    def _format_symptom_entry(self, entry: SymptomEntry, preferences: Optional[AIContextPreferences] = None) -> Dict[str, Any]:
        """Format symptom entry for AI context."""
        formatted = {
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
            'triggers': entry.triggers
        }
        
        if preferences and preferences.include_metadata:
            formatted['created_at'] = entry.created_at.isoformat()
        
        return formatted
    
    def _format_medication(self, medication: Medication, preferences: Optional[AIContextPreferences] = None) -> Dict[str, Any]:
        """Format medication for AI context."""
        formatted = {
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
            'is_active': medication.is_active
        }
        
        if preferences and preferences.include_metadata:
            formatted['created_at'] = medication.created_at.isoformat()
        
        return formatted
    
    def get_supported_patterns(self) -> Dict[str, str]:
        """Get list of supported @-mention patterns."""
        return {
            'journal_entry': '@journal:entry-id - Specific journal entry',
            'journal_all': '@journal:all - All journal entries',
            'journal_recent': '@journal:recent - Recent journal entries (7 days)',
            'journal_last7days': '@journal:last7days - Journal entries from last 7 days',
            'journal_last30days': '@journal:last30days - Journal entries from last 30 days',
            'journal_thismonth': '@journal:thismonth - Journal entries from this month',
            'journal_lastmonth': '@journal:lastmonth - Journal entries from last month',
            'symptoms_all': '@symptoms:all - All symptom logs',
            'symptoms_recent': '@symptoms:recent - Recent symptom logs (7 days)',
            'symptoms_last7days': '@symptoms:last7days - Symptom logs from last 7 days',
            'symptoms_last30days': '@symptoms:last30days - Symptom logs from last 30 days',
            'symptoms_thismonth': '@symptoms:thismonth - Symptom logs from this month',
            'medications_all': '@medications:all - All medications',
            'medications_current': '@medications:current - Current active medications',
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
