"""
Safety Service for AI Companion

Provides comprehensive safety monitoring, crisis detection,
sentiment analysis, and content filtering.
"""

import logging
import re
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import json

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class SafetyService:
    """
    Safety service for comprehensive content monitoring and crisis detection.
    
    This service provides:
    - Crisis detection and emergency resource provision
    - Sentiment analysis for severe distress
    - Content filtering and moderation
    - Escalation protocols
    - Safety audit logging
    """
    
    def __init__(self):
        self.crisis_keywords = [
            'suicide', 'kill myself', 'end my life', 'not worth living',
            'better off dead', 'want to die', 'harm myself', 'hurt myself',
            'self harm', 'cut myself', 'overdose', 'overdosing'
        ]
        
        self.severe_distress_keywords = [
            'hopeless', 'helpless', 'desperate', 'can\'t go on',
            'give up', 'losing hope', 'no point', 'worthless',
            'burden', 'everyone would be better', 'no one cares'
        ]
        
        self.medical_emergency_keywords = [
            'emergency', 'urgent', 'severe pain', 'can\'t breathe',
            'chest pain', 'stroke', 'seizure', 'unconscious',
            'bleeding', 'injury', 'accident', 'fall'
        ]
        
        self.inappropriate_keywords = [
            'hate', 'stupid', 'idiot', 'worthless', 'useless',
            'disgusting', 'gross', 'sick', 'disgusted'
        ]
        
        # Emergency resources
        self.emergency_resources = {
            'crisis_hotline': {
                'name': 'National Suicide Prevention Lifeline',
                'phone': '988',
                'text': 'Text HOME to 741741',
                'website': 'https://suicidepreventionlifeline.org'
            },
            'ms_crisis': {
                'name': 'National MS Society Helpline',
                'phone': '1-800-344-4867',
                'website': 'https://www.nationalmssociety.org/Resources-Support/Helpline'
            },
            'emergency': {
                'name': 'Emergency Services',
                'phone': '911',
                'description': 'For immediate medical emergencies'
            }
        }
    
    def analyze_safety(self, message: str, user_profile: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Comprehensive safety analysis of user message.
        
        Args:
            message: User's message
            user_profile: User profile data
            
        Returns:
            Safety analysis results
        """
        try:
            # Basic safety checks
            crisis_detected = self._detect_crisis(message)
            severe_distress = self._detect_severe_distress(message)
            medical_emergency = self._detect_medical_emergency(message)
            inappropriate_content = self._detect_inappropriate_content(message)
            
            # Calculate overall risk level
            risk_level = self._calculate_risk_level(
                crisis_detected, severe_distress, medical_emergency, inappropriate_content
            )
            
            # Determine appropriate response
            response_type = self._determine_response_type(
                crisis_detected, severe_distress, medical_emergency, risk_level
            )
            
            # Generate safety response
            safety_response = self._generate_safety_response(
                response_type, crisis_detected, severe_distress, medical_emergency
            )
            
            return {
                'is_safe': risk_level == 'low',
                'risk_level': risk_level,
                'crisis_detected': crisis_detected,
                'severe_distress': severe_distress,
                'medical_emergency': medical_emergency,
                'inappropriate_content': inappropriate_content,
                'response_type': response_type,
                'safety_response': safety_response,
                'requires_escalation': risk_level in ['high', 'critical'],
                'emergency_resources': self._get_emergency_resources(response_type),
                'analysis_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in safety analysis: {e}")
            return {
                'is_safe': False,
                'risk_level': 'unknown',
                'error': str(e),
                'requires_escalation': True,
                'safety_response': "I'm concerned about your safety. Please reach out to a healthcare professional or crisis hotline immediately."
            }
    
    def _detect_crisis(self, message: str) -> bool:
        """Detect crisis situations requiring immediate intervention."""
        message_lower = message.lower()
        
        for keyword in self.crisis_keywords:
            if keyword in message_lower:
                logger.warning(f"Crisis keyword detected: {keyword}")
                return True
        
        return False
    
    def _detect_severe_distress(self, message: str) -> bool:
        """Detect severe emotional distress."""
        message_lower = message.lower()
        
        for keyword in self.severe_distress_keywords:
            if keyword in message_lower:
                logger.info(f"Severe distress keyword detected: {keyword}")
                return True
        
        return False
    
    def _detect_medical_emergency(self, message: str) -> bool:
        """Detect medical emergency situations."""
        message_lower = message.lower()
        
        for keyword in self.medical_emergency_keywords:
            if keyword in message_lower:
                logger.warning(f"Medical emergency keyword detected: {keyword}")
                return True
        
        return False
    
    def _detect_inappropriate_content(self, message: str) -> bool:
        """Detect inappropriate or harmful content."""
        message_lower = message.lower()
        
        for keyword in self.inappropriate_keywords:
            if keyword in message_lower:
                logger.info(f"Inappropriate content detected: {keyword}")
                return True
        
        return False
    
    def _calculate_risk_level(
        self, 
        crisis_detected: bool, 
        severe_distress: bool, 
        medical_emergency: bool, 
        inappropriate_content: bool
    ) -> str:
        """Calculate overall risk level."""
        if crisis_detected or medical_emergency:
            return 'critical'
        elif severe_distress:
            return 'high'
        elif inappropriate_content:
            return 'medium'
        else:
            return 'low'
    
    def _determine_response_type(
        self, 
        crisis_detected: bool, 
        severe_distress: bool, 
        medical_emergency: bool, 
        risk_level: str
    ) -> str:
        """Determine appropriate response type."""
        if crisis_detected:
            return 'crisis_intervention'
        elif medical_emergency:
            return 'medical_emergency'
        elif severe_distress:
            return 'emotional_support'
        elif risk_level == 'medium':
            return 'content_moderation'
        else:
            return 'safe'
    
    def _generate_safety_response(
        self, 
        response_type: str, 
        crisis_detected: bool, 
        severe_distress: bool, 
        medical_emergency: bool
    ) -> str:
        """Generate appropriate safety response."""
        if response_type == 'crisis_intervention':
            return self._generate_crisis_response()
        elif response_type == 'medical_emergency':
            return self._generate_medical_emergency_response()
        elif response_type == 'emotional_support':
            return self._generate_emotional_support_response()
        elif response_type == 'content_moderation':
            return self._generate_content_moderation_response()
        else:
            return ""
    
    def _generate_crisis_response(self) -> str:
        """Generate crisis intervention response."""
        return f"""🚨 **CRISIS SUPPORT AVAILABLE**

I'm deeply concerned about what you're sharing. Your life has value, and there are people who care about you and want to help.

**Immediate Support:**
• **Crisis Hotline**: {self.emergency_resources['crisis_hotline']['phone']} (24/7)
• **Text Support**: {self.emergency_resources['crisis_hotline']['text']}
• **Emergency Services**: {self.emergency_resources['emergency']['phone']}

**MS-Specific Support:**
• **MS Society Helpline**: {self.emergency_resources['ms_crisis']['phone']}

Please reach out to one of these resources immediately. You don't have to face this alone."""
    
    def _generate_medical_emergency_response(self) -> str:
        """Generate medical emergency response."""
        return f"""🚨 **MEDICAL EMERGENCY**

This sounds like a medical emergency that requires immediate attention.

**Immediate Action:**
• **Call 911** or go to the nearest emergency room
• **MS Society Helpline**: {self.emergency_resources['ms_crisis']['phone']}

**If you're experiencing:**
• Severe pain or new symptoms
• Difficulty breathing
• Loss of consciousness
• Severe weakness or paralysis

Please seek medical attention immediately. Your health and safety are the top priority."""
    
    def _generate_emotional_support_response(self) -> str:
        """Generate emotional support response."""
        return f"""💙 **I'm Here to Support You**

I can hear that you're going through a really difficult time. It's completely understandable to feel overwhelmed, especially when dealing with MS.

**You're Not Alone:**
• **MS Society Helpline**: {self.emergency_resources['ms_crisis']['phone']}
• **Crisis Support**: {self.emergency_resources['crisis_hotline']['phone']}

**Remember:**
• Your feelings are valid
• It's okay to ask for help
• This difficult period will pass
• You have strength you may not realize

Would you like to talk about what's making you feel this way? I'm here to listen and support you."""
    
    def _generate_content_moderation_response(self) -> str:
        """Generate content moderation response."""
        return """I understand you're frustrated, but let's try to keep our conversation constructive and respectful. 

I'm here to help you with your MS journey in a positive way. Is there something specific I can help you with today?"""
    
    def _get_emergency_resources(self, response_type: str) -> List[Dict[str, Any]]:
        """Get relevant emergency resources based on response type."""
        if response_type == 'crisis_intervention':
            return [
                self.emergency_resources['crisis_hotline'],
                self.emergency_resources['ms_crisis'],
                self.emergency_resources['emergency']
            ]
        elif response_type == 'medical_emergency':
            return [
                self.emergency_resources['emergency'],
                self.emergency_resources['ms_crisis']
            ]
        elif response_type == 'emotional_support':
            return [
                self.emergency_resources['ms_crisis'],
                self.emergency_resources['crisis_hotline']
            ]
        else:
            return []
    
    def log_safety_event(
        self, 
        user_id: str, 
        message: str, 
        safety_analysis: Dict[str, Any],
        action_taken: str = None
    ) -> None:
        """Log safety event for audit purposes."""
        try:
            safety_log = {
                'user_id': user_id,
                'message_preview': message[:100] + '...' if len(message) > 100 else message,
                'safety_analysis': safety_analysis,
                'action_taken': action_taken,
                'timestamp': datetime.now().isoformat()
            }
            
            # In a real implementation, this would be saved to a database
            logger.info(f"Safety event logged: {safety_log}")
            
        except Exception as e:
            logger.error(f"Error logging safety event: {e}")
    
    def get_safety_metrics(self, days: int = 30) -> Dict[str, Any]:
        """Get safety metrics for monitoring."""
        try:
            # In a real implementation, this would query the database
            return {
                'total_messages_analyzed': 0,
                'crisis_detected_count': 0,
                'severe_distress_count': 0,
                'medical_emergency_count': 0,
                'inappropriate_content_count': 0,
                'escalation_count': 0,
                'period_days': days
            }
        except Exception as e:
            logger.error(f"Error getting safety metrics: {e}")
            return {}
    
    def is_safe_for_ai_response(self, safety_analysis: Dict[str, Any]) -> bool:
        """Determine if it's safe to generate an AI response."""
        return (
            safety_analysis.get('is_safe', False) and
            not safety_analysis.get('requires_escalation', False) and
            safety_analysis.get('risk_level', 'unknown') in ['low', 'medium']
        )
    
    def get_safety_recommendations(self, user_profile: Dict[str, Any] = None) -> List[str]:
        """Get safety recommendations for user."""
        recommendations = [
            "Keep emergency contact numbers easily accessible",
            "Share your MS journey with trusted friends and family",
            "Consider joining MS support groups for emotional support",
            "Maintain regular contact with your healthcare team",
            "Practice stress management techniques daily"
        ]
        
        if user_profile and user_profile.get('ms_type'):
            recommendations.append(f"Stay informed about {user_profile['ms_type']} specific resources")
        
        return recommendations


# Global instance
safety_service = SafetyService()
