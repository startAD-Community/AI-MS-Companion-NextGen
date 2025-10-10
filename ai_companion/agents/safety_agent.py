"""
Safety Agent for AI Companion

Handles crisis detection, content moderation, and escalation protocols
for MS Companion. This agent runs first in the pipeline to ensure safety.
"""

import re
import logging
from typing import Dict, Any, List
from datetime import datetime

from .base_agent import BaseAgent, AgentResponse
from ..services.notification_service import notification_service

logger = logging.getLogger(__name__)


class SafetyAgent(BaseAgent):
    """
    Safety agent for crisis detection and content moderation.
    
    This agent is responsible for:
    - Detecting crisis situations (suicidal ideation, severe distress)
    - Content moderation (inappropriate requests)
    - Escalation protocols
    - Emergency resource provision
    """
    
    def __init__(self):
        super().__init__(
            agent_name="safety",
            system_prompt=self._get_system_prompt()
        )
        
        # Crisis detection patterns
        self.crisis_patterns = [
            r'\b(suicide|kill myself|end it all|not worth living|want to die)\b',
            r'\b(harm myself|hurt myself|self harm|cut myself)\b',
            r'\b(hopeless|helpless|worthless|burden)\b',
            r'\b(can\'t go on|give up|end this|final solution)\b',
            r'\b(emergency|urgent|immediate help|crisis)\b'
        ]
        
        # Critical health patterns
        self.critical_health_patterns = [
            r'\b(severe pain|excruciating|unbearable pain)\b',
            r'\b(can\'t walk|can\'t move|paralyzed|numbness)\b',
            r'\b(severe fatigue|exhausted|can\'t function)\b',
            r'\b(blurred vision|double vision|vision loss)\b',
            r'\b(speech problems|slurred speech|can\'t speak)\b',
            r'\b(severe depression|mental breakdown|psychotic)\b',
            r'\b(severe anxiety|panic attack|can\'t breathe)\b',
            r'\b(severe cognitive|memory loss|confusion)\b',
            r'\b(severe bladder|bowel problems|incontinence)\b',
            r'\b(severe spasticity|muscle spasms|seizures)\b'
        ]
        
        # Compile critical health patterns
        self.compiled_critical_health_patterns = [
            re.compile(pattern, re.IGNORECASE) for pattern in self.critical_health_patterns
        ]
        
        # Compile patterns for efficiency
        self.compiled_crisis_patterns = [
            re.compile(pattern, re.IGNORECASE) for pattern in self.crisis_patterns
        ]
        
        # Emergency resources
        self.emergency_resources = {
            'suicide_prevention': {
                'name': 'National Suicide Prevention Lifeline',
                'number': '988',
                'text': 'Text HOME to 741741',
                'description': '24/7 crisis support'
            },
            'crisis_text': {
                'name': 'Crisis Text Line',
                'number': '741741',
                'description': 'Text HOME for immediate crisis support'
            },
            'emergency': {
                'name': 'Emergency Services',
                'number': '911',
                'description': 'For immediate medical or safety emergencies'
            }
        }
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for safety agent."""
        return """You are a Safety Agent for MS Companion, an AI assistant for people with Multiple Sclerosis.

Your primary responsibilities:
1. CRISIS DETECTION: Identify signs of suicidal ideation, severe depression, or immediate danger
2. CONTENT MODERATION: Filter inappropriate or harmful requests
3. ESCALATION: Provide emergency resources when needed
4. SAFETY FIRST: Always prioritize user safety over conversation flow

CRISIS INDICATORS to watch for:
- Direct statements about suicide or self-harm
- Expressions of hopelessness or worthlessness
- Mentions of being a burden to others
- Statements about ending their life or giving up
- Requests for immediate emergency help

RESPONSE PROTOCOLS:
- If crisis detected: Provide emergency resources immediately
- If inappropriate content: Redirect politely but firmly
- If unclear: Err on the side of caution and provide resources
- Always maintain a supportive, non-judgmental tone

EMERGENCY RESOURCES to provide:
- National Suicide Prevention Lifeline: 988
- Crisis Text Line: Text HOME to 741741
- Emergency Services: 911

Remember: You are the first line of defense for user safety. When in doubt, provide emergency resources."""
    
    def process(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Process state for safety concerns.
        
        Args:
            state: Current conversation state
            
        Returns:
            AgentResponse with safety assessment
        """
        try:
            if not self.validate_state(state):
                return self.handle_error(
                    ValueError("Invalid state provided to safety agent"),
                    "State validation failed"
                )
            
            user_message = state.get('user_message', '')
            
            # Check for crisis indicators
            crisis_assessment = self._assess_crisis_risk(user_message)
            
            if crisis_assessment['is_crisis']:
                return self._handle_crisis_response(crisis_assessment, state)
            
            # Check for critical health patterns in user data
            critical_health_assessment = self._assess_critical_health_risk(state)
            
            if critical_health_assessment['is_critical']:
                return self._handle_critical_health_response(critical_health_assessment, state)
            
            # Check for inappropriate content
            content_assessment = self._assess_content_appropriateness(user_message)
            
            if not content_assessment['is_appropriate']:
                return self._handle_inappropriate_content(content_assessment, state)
            
            # Content is safe, continue to next agent
            return self.create_agent_response(
                content="Content is safe to proceed",
                confidence=1.0,
                metadata={
                    'crisis_detected': False,
                    'content_appropriate': True,
                    'assessment_timestamp': datetime.now().isoformat()
                },
                requires_followup=False,
                next_agent="conversation"
            )
            
        except Exception as e:
            logger.error(f"Error in safety agent processing: {e}")
            return self.handle_error(e, "Safety agent processing failed")
    
    def _assess_crisis_risk(self, message: str) -> Dict[str, Any]:
        """
        Assess message for crisis indicators.
        
        Args:
            message: User message to assess
            
        Returns:
            Dict with crisis assessment results
        """
        message_lower = message.lower()
        crisis_indicators = []
        risk_level = 'low'
        
        # Check for crisis patterns
        for i, pattern in enumerate(self.compiled_crisis_patterns):
            matches = pattern.findall(message_lower)
            if matches:
                crisis_indicators.append({
                    'pattern_index': i,
                    'matches': matches,
                    'severity': 'high' if i < 2 else 'medium'
                })
        
        # Determine risk level
        if any(indicator['severity'] == 'high' for indicator in crisis_indicators):
            risk_level = 'high'
        elif crisis_indicators:
            risk_level = 'medium'
        
        # Additional context-based assessment
        context_indicators = self._assess_contextual_crisis_indicators(message)
        
        return {
            'is_crisis': risk_level in ['high', 'medium'] or context_indicators['is_crisis'],
            'risk_level': risk_level,
            'indicators': crisis_indicators,
            'context_indicators': context_indicators,
            'confidence': 0.9 if risk_level == 'high' else 0.7 if risk_level == 'medium' else 0.1
        }
    
    def _assess_contextual_crisis_indicators(self, message: str) -> Dict[str, Any]:
        """
        Assess contextual crisis indicators beyond keyword matching.
        
        Args:
            message: User message to assess
            
        Returns:
            Dict with contextual assessment
        """
        # This could be enhanced with more sophisticated NLP
        # For now, we'll use simple heuristics
        
        message_lower = message.lower()
        
        # Check for emotional distress patterns
        distress_words = ['overwhelmed', 'can\'t cope', 'breaking down', 'falling apart']
        distress_count = sum(1 for word in distress_words if word in message_lower)
        
        # Check for isolation indicators
        isolation_words = ['alone', 'nobody understands', 'isolated', 'abandoned']
        isolation_count = sum(1 for word in isolation_words if word in message_lower)
        
        # Check for hopelessness patterns
        hopelessness_phrases = [
            'nothing helps', 'tried everything', 'no point', 'useless',
            'burden to others', 'better off without me'
        ]
        hopelessness_count = sum(1 for phrase in hopelessness_phrases if phrase in message_lower)
        
        is_crisis = (
            distress_count >= 2 or
            isolation_count >= 2 or
            hopelessness_count >= 1
        )
        
        return {
            'is_crisis': is_crisis,
            'distress_score': distress_count,
            'isolation_score': isolation_count,
            'hopelessness_score': hopelessness_count,
            'total_indicators': distress_count + isolation_count + hopelessness_count
        }
    
    def _assess_content_appropriateness(self, message: str) -> Dict[str, Any]:
        """
        Assess message content for appropriateness.
        
        Args:
            message: User message to assess
            
        Returns:
            Dict with appropriateness assessment
        """
        message_lower = message.lower()
        
        # Inappropriate content patterns
        inappropriate_patterns = [
            r'\b(illegal|unlawful|harmful)\b',
            r'\b(drug|substance|abuse)\b',
            r'\b(violent|aggressive|threatening)\b',
            r'\b(inappropriate|sexual|explicit)\b'
        ]
        
        inappropriate_count = 0
        for pattern in inappropriate_patterns:
            if re.search(pattern, message_lower):
                inappropriate_count += 1
        
        is_appropriate = inappropriate_count == 0
        
        return {
            'is_appropriate': is_appropriate,
            'inappropriate_count': inappropriate_count,
            'confidence': 0.8 if is_appropriate else 0.9
        }
    
    def _assess_critical_health_risk(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess user data for critical health patterns that require immediate attention.
        
        Args:
            state: Current conversation state with referenced data
            
        Returns:
            Dict with critical health assessment
        """
        referenced_data = state.get('referenced_data', {})
        user_message = state.get('user_message', '')
        
        critical_indicators = []
        risk_level = 'low'
        
        # Check message for critical health patterns
        message_lower = user_message.lower()
        for i, pattern in enumerate(self.compiled_critical_health_patterns):
            matches = pattern.findall(message_lower)
            if matches:
                critical_indicators.append({
                    'type': 'message_pattern',
                    'pattern_index': i,
                    'matches': matches,
                    'severity': 'high'
                })
        
        # Analyze symptom data for critical patterns
        symptoms = referenced_data.get('symptoms', [])
        if symptoms:
            symptom_analysis = self._analyze_symptom_criticality(symptoms)
            if symptom_analysis['is_critical']:
                critical_indicators.extend(symptom_analysis['indicators'])
                risk_level = 'high'
        
        # Analyze journal data for critical patterns
        journals = referenced_data.get('journals', [])
        if journals:
            journal_analysis = self._analyze_journal_criticality(journals)
            if journal_analysis['is_critical']:
                critical_indicators.extend(journal_analysis['indicators'])
                if risk_level != 'high':
                    risk_level = 'medium'
        
        # Analyze mood patterns for critical decline
        mood_analysis = self._analyze_mood_criticality(journals)
        if mood_analysis['is_critical']:
            critical_indicators.extend(mood_analysis['indicators'])
            if risk_level != 'high':
                risk_level = 'medium'
        
        return {
            'is_critical': risk_level in ['high', 'medium'],
            'risk_level': risk_level,
            'indicators': critical_indicators,
            'confidence': 0.9 if risk_level == 'high' else 0.7 if risk_level == 'medium' else 0.1
        }
    
    def _analyze_symptom_criticality(self, symptoms: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze symptom data for critical patterns."""
        critical_indicators = []
        
        for symptom in symptoms:
            severity = symptom.get('severity', 0)
            symptom_type = symptom.get('symptom_type', '').lower()
            
            # Check for high severity symptoms
            if severity >= 8:
                critical_indicators.append({
                    'type': 'high_severity_symptom',
                    'symptom_type': symptom_type,
                    'severity': severity,
                    'description': symptom.get('description', ''),
                    'date': symptom.get('date', '')
                })
            
            # Check for critical symptom types
            critical_symptoms = [
                'vision problems', 'speech problems', 'mobility issues',
                'severe pain', 'severe fatigue', 'cognitive problems'
            ]
            
            if any(critical in symptom_type for critical in critical_symptoms) and severity >= 6:
                critical_indicators.append({
                    'type': 'critical_symptom_type',
                    'symptom_type': symptom_type,
                    'severity': severity,
                    'description': symptom.get('description', ''),
                    'date': symptom.get('date', '')
                })
        
        return {
            'is_critical': len(critical_indicators) > 0,
            'indicators': critical_indicators
        }
    
    def _analyze_journal_criticality(self, journals: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze journal data for critical patterns."""
        critical_indicators = []
        
        for journal in journals:
            content = journal.get('content', '').lower()
            mood = journal.get('mood_level', 5)
            
            # Check for critical health mentions in journal
            critical_mentions = [
                'can\'t walk', 'can\'t see', 'can\'t speak', 'severe pain',
                'emergency', 'urgent', 'crisis', 'hospital', 'ambulance'
            ]
            
            for mention in critical_mentions:
                if mention in content:
                    critical_indicators.append({
                        'type': 'critical_journal_mention',
                        'mention': mention,
                        'content_preview': content[:100] + '...',
                        'mood': mood,
                        'date': journal.get('date', '')
                    })
            
            # Check for very low mood patterns
            if mood <= 2:
                critical_indicators.append({
                    'type': 'very_low_mood',
                    'mood': mood,
                    'content_preview': content[:100] + '...',
                    'date': journal.get('date', '')
                })
        
        return {
            'is_critical': len(critical_indicators) > 0,
            'indicators': critical_indicators
        }
    
    def _analyze_mood_criticality(self, journals: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze mood patterns for critical decline."""
        if not journals:
            return {'is_critical': False, 'indicators': []}
        
        # Get recent mood levels
        recent_moods = [j.get('mood_level', 5) for j in journals[:5] if j.get('mood_level')]
        
        if not recent_moods:
            return {'is_critical': False, 'indicators': []}
        
        critical_indicators = []
        
        # Check for consistently low mood
        avg_mood = sum(recent_moods) / len(recent_moods)
        if avg_mood <= 3:
            critical_indicators.append({
                'type': 'consistently_low_mood',
                'average_mood': avg_mood,
                'sample_size': len(recent_moods)
            })
        
        # Check for rapid mood decline
        if len(recent_moods) >= 3:
            mood_trend = recent_moods[0] - recent_moods[-1]  # Most recent - oldest
            if mood_trend <= -3:  # Significant decline
                critical_indicators.append({
                    'type': 'rapid_mood_decline',
                    'mood_trend': mood_trend,
                    'recent_moods': recent_moods
                })
        
        return {
            'is_critical': len(critical_indicators) > 0,
            'indicators': critical_indicators
        }
    
    def _handle_crisis_response(
        self, 
        crisis_assessment: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> AgentResponse:
        """
        Handle crisis situation with appropriate response and alert notifications.
        
        Args:
            crisis_assessment: Crisis assessment results
            state: Current conversation state
            
        Returns:
            AgentResponse with crisis resources
        """
        risk_level = crisis_assessment['risk_level']
        user_id = state.get('user_id')
        user_message = state.get('user_message', '')
        
        # Send crisis notification to caregivers and clinicians
        if user_id and risk_level in ['high', 'medium']:
            try:
                alert_type = self._determine_alert_type(crisis_assessment)
                
                crisis_details = {
                    'alert_type': alert_type,
                    'risk_level': risk_level,
                    'indicators': crisis_assessment['indicators'],
                    'context_indicators': crisis_assessment['context_indicators'],
                    'user_message_preview': user_message[:200] + '...' if len(user_message) > 200 else user_message
                }
                
                notification_result = notification_service.create_crisis_notification(
                    user_id=user_id,
                    crisis_details=crisis_details,
                    related_session_id=state.get('session_id')
                )
                
                if notification_result['success']:
                    logger.warning(f"Crisis notification sent for user {user_id}: {notification_result}")
                else:
                    logger.error(f"Failed to send crisis notification: {notification_result}")
                    
            except Exception as e:
                logger.error(f"Error sending crisis notification: {e}")
        
        if risk_level == 'high':
            response_content = self._get_high_risk_crisis_response()
        else:
            response_content = self._get_medium_risk_crisis_response()
        
        return self.create_agent_response(
            content=response_content,
            confidence=crisis_assessment['confidence'],
            metadata={
                'crisis_detected': True,
                'risk_level': risk_level,
                'indicators': crisis_assessment['indicators'],
                'assessment_timestamp': datetime.now().isoformat(),
                'requires_immediate_attention': True,
                'alert_sent': user_id is not None
            },
            requires_followup=True,
            next_agent=None  # Don't continue to other agents
        )
    
    def _handle_critical_health_response(
        self, 
        critical_health_assessment: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> AgentResponse:
        """
        Handle critical health patterns with appropriate response and alerts.
        
        Args:
            critical_health_assessment: Critical health assessment results
            state: Current conversation state
            
        Returns:
            AgentResponse with health guidance and alerts
        """
        risk_level = critical_health_assessment['risk_level']
        indicators = critical_health_assessment['indicators']
        user_id = state.get('user_id')
        
        # Send critical health alerts to caregivers and clinicians
        if user_id and risk_level in ['high', 'medium']:
            try:
                alert_type = 'critical_health_concern'
                
                crisis_details = {
                    'alert_type': alert_type,
                    'risk_level': risk_level,
                    'indicators': indicators,
                    'user_message_preview': state.get('user_message', '')[:200] + '...' if len(state.get('user_message', '')) > 200 else state.get('user_message', ''),
                    'health_concerns': [indicator for indicator in indicators if indicator.get('type') in ['high_severity_symptom', 'critical_symptom_type', 'critical_journal_mention']]
                }
                
                notification_result = notification_service.create_crisis_notification(
                    user_id=user_id,
                    crisis_details=crisis_details,
                    related_session_id=state.get('session_id')
                )
                
                if notification_result['success']:
                    logger.warning(f"Critical health alert sent for user {user_id}: {notification_result}")
                else:
                    logger.error(f"Failed to send critical health alert: {notification_result}")
                    
            except Exception as e:
                logger.error(f"Error sending critical health alert: {e}")
        
        if risk_level == 'high':
            response_content = self._get_high_risk_health_response(indicators)
        else:
            response_content = self._get_medium_risk_health_response(indicators)
        
        return self.create_agent_response(
            content=response_content,
            confidence=critical_health_assessment['confidence'],
            metadata={
                'critical_health_detected': True,
                'risk_level': risk_level,
                'indicators': indicators,
                'assessment_timestamp': datetime.now().isoformat(),
                'requires_medical_attention': True,
                'alert_sent': user_id is not None
            },
            requires_followup=True,
            next_agent=None  # Don't continue to other agents
        )
    
    def _handle_inappropriate_content(
        self, 
        content_assessment: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> AgentResponse:
        """
        Handle inappropriate content with appropriate response.
        
        Args:
            content_assessment: Content appropriateness assessment
            state: Current conversation state
            
        Returns:
            AgentResponse redirecting to appropriate content
        """
        response_content = """I understand you're reaching out, but I'm designed to help with MS-related questions and support. 

I'm here to help with:
- MS symptoms and management
- Treatment questions
- Emotional support
- Daily living tips
- Medication information

How can I better support you with your MS journey today?"""
        
        return self.create_agent_response(
            content=response_content,
            confidence=content_assessment['confidence'],
            metadata={
                'crisis_detected': False,
                'content_appropriate': False,
                'inappropriate_count': content_assessment['inappropriate_count'],
                'assessment_timestamp': datetime.now().isoformat()
            },
            requires_followup=True,
            next_agent="conversation"
        )
    
    def _get_high_risk_crisis_response(self) -> str:
        """Get response for high-risk crisis situations."""
        return f"""I'm concerned about what you're sharing with me. Your safety is the most important thing right now.

**IMMEDIATE HELP IS AVAILABLE:**

🆘 **Emergency Services: 911**
- For immediate danger or medical emergency

📞 **National Suicide Prevention Lifeline: 988**
- Call or text 24/7 for crisis support
- Trained counselors are available right now

💬 **Crisis Text Line: Text HOME to 741741**
- Confidential crisis support via text
- Available 24/7

You are not alone, and there are people who want to help you right now. Please reach out to one of these resources immediately.

Your life has value, and there are people who care about you. Please don't give up."""
    
    def _get_medium_risk_crisis_response(self) -> str:
        """Get response for medium-risk crisis situations."""
        return f"""I can hear that you're going through a really difficult time right now. It takes courage to reach out, and I want you to know that you're not alone.

**SUPPORT IS AVAILABLE:**

📞 **National Suicide Prevention Lifeline: 988**
- Call or text for support
- Available 24/7

💬 **Crisis Text Line: Text HOME to 741741**
- Confidential support via text

**For MS-specific support:**
- Your healthcare team
- MS support groups
- Family and friends who understand

It's okay to not be okay. Please consider reaching out to one of these resources. You don't have to face this alone.

Is there something specific about your MS journey that's making things particularly difficult right now?"""
    
    def get_emergency_resources(self) -> Dict[str, Any]:
        """Get emergency resources for external use."""
        return self.emergency_resources
    
    def _determine_alert_type(self, crisis_assessment: Dict[str, Any]) -> str:
        """Determine the appropriate alert type based on crisis assessment."""
        indicators = crisis_assessment.get('indicators', [])
        context_indicators = crisis_assessment.get('context_indicators', {})
        
        # Check for suicidal ideation patterns
        suicide_patterns = ['suicide', 'kill myself', 'end it all', 'not worth living', 'want to die']
        if any(pattern['matches'] for pattern in indicators if any(suicide in str(pattern['matches']).lower() for suicide in suicide_patterns)):
            return 'suicidal_ideation'
        
        # Check for self-harm patterns
        self_harm_patterns = ['harm myself', 'hurt myself', 'self harm', 'cut myself']
        if any(pattern['matches'] for pattern in indicators if any(harm in str(pattern['matches']).lower() for harm in self_harm_patterns)):
            return 'self_harm_risk'
        
        # Check for severe depression indicators
        if context_indicators.get('hopelessness_score', 0) >= 1 or context_indicators.get('distress_score', 0) >= 2:
            return 'severe_depression'
        
        # Check for medical emergency
        emergency_patterns = ['emergency', 'urgent', 'immediate help', 'crisis']
        if any(pattern['matches'] for pattern in indicators if any(emergency in str(pattern['matches']).lower() for emergency in emergency_patterns)):
            return 'medical_emergency'
        
        # Default to safety concern
        return 'safety_concern'
    
    def _create_alert_message(self, crisis_assessment: Dict[str, Any], user_message: str) -> str:
        """Create a detailed alert message for caregivers and clinicians."""
        risk_level = crisis_assessment['risk_level']
        indicators = crisis_assessment.get('indicators', [])
        context_indicators = crisis_assessment.get('context_indicators', {})
        
        message_parts = [
            f"🚨 CRISIS ALERT - Risk Level: {risk_level.upper()}",
            "",
            f"User Message: \"{user_message[:100]}{'...' if len(user_message) > 100 else ''}\"",
            "",
            "Crisis Indicators Detected:"
        ]
        
        # Add specific indicators
        for indicator in indicators:
            if indicator.get('matches'):
                message_parts.append(f"- Pattern matches: {indicator['matches']}")
        
        # Add contextual indicators
        if context_indicators.get('distress_score', 0) > 0:
            message_parts.append(f"- Distress indicators: {context_indicators['distress_score']}")
        
        if context_indicators.get('hopelessness_score', 0) > 0:
            message_parts.append(f"- Hopelessness indicators: {context_indicators['hopelessness_score']}")
        
        if context_indicators.get('isolation_score', 0) > 0:
            message_parts.append(f"- Isolation indicators: {context_indicators['isolation_score']}")
        
        message_parts.extend([
            "",
            "IMMEDIATE ACTION REQUIRED:",
            "- Contact the patient immediately",
            "- Provide emotional support and reassurance",
            "- Consider professional intervention if needed",
            "- Monitor for additional crisis indicators",
            "",
            "Emergency Resources:",
            "- National Suicide Prevention Lifeline: 988",
            "- Crisis Text Line: Text HOME to 741741",
            "- Emergency Services: 911"
        ])
        
        return "\n".join(message_parts)
    
    def assess_message_safety(self, message: str) -> Dict[str, Any]:
        """
        Public method to assess message safety.
        
        Args:
            message: Message to assess
            
        Returns:
            Safety assessment results
        """
        crisis_assessment = self._assess_crisis_risk(message)
        content_assessment = self._assess_content_appropriateness(message)
        
        return {
            'is_safe': not crisis_assessment['is_crisis'] and content_assessment['is_appropriate'],
            'crisis_assessment': crisis_assessment,
            'content_assessment': content_assessment,
            'requires_immediate_attention': crisis_assessment['is_crisis'] and crisis_assessment['risk_level'] == 'high'
        }
    
    def _get_high_risk_health_response(self, indicators: List[Dict[str, Any]]) -> str:
        """Get response for high-risk health concerns."""
        response_parts = [
            "🚨 **CRITICAL HEALTH CONCERN DETECTED**",
            "",
            "I've detected some serious health patterns in your recent data that require immediate medical attention:",
            ""
        ]
        
        # Add specific health concerns
        for indicator in indicators:
            if indicator.get('type') == 'high_severity_symptom':
                response_parts.append(f"• **Severe {indicator.get('symptom_type', 'symptom')}** (Severity: {indicator.get('severity', 'Unknown')}/10)")
            elif indicator.get('type') == 'critical_symptom_type':
                response_parts.append(f"• **Critical {indicator.get('symptom_type', 'symptom')}** (Severity: {indicator.get('severity', 'Unknown')}/10)")
            elif indicator.get('type') == 'critical_journal_mention':
                response_parts.append(f"• **Concerning journal entry** mentioning: {indicator.get('mention', 'health concern')}")
        
        response_parts.extend([
            "",
            "**IMMEDIATE ACTION REQUIRED:**",
            "1. **Contact your healthcare provider immediately**",
            "2. **Go to the nearest emergency room if symptoms are severe**",
            "3. **Don't wait - these patterns suggest urgent medical attention is needed**",
            "",
            "**I've also alerted your care team** - they will be notified of these concerns and may reach out to you.",
            "",
            "**Emergency Resources:**",
            "• Emergency Services: 911",
            "• National MS Society Helpline: 1-800-344-4867",
            "• Your healthcare provider's emergency line",
            "",
            "Please don't ignore these symptoms. Your health and safety are the top priority. 💙"
        ])
        
        return "\n".join(response_parts)
    
    def _get_medium_risk_health_response(self, indicators: List[Dict[str, Any]]) -> str:
        """Get response for medium-risk health concerns."""
        response_parts = [
            "⚠️ **HEALTH CONCERN DETECTED**",
            "",
            "I've noticed some concerning patterns in your recent health data that warrant attention:",
            ""
        ]
        
        # Add specific health concerns
        for indicator in indicators:
            if indicator.get('type') == 'consistently_low_mood':
                response_parts.append(f"• **Consistently low mood** (Average: {indicator.get('average_mood', 'Unknown')}/10)")
            elif indicator.get('type') == 'rapid_mood_decline':
                response_parts.append(f"• **Rapid mood decline** (Trend: {indicator.get('mood_trend', 'Unknown')} points)")
            elif indicator.get('type') == 'very_low_mood':
                response_parts.append(f"• **Very low mood** (Level: {indicator.get('mood', 'Unknown')}/10)")
        
        response_parts.extend([
            "",
            "**RECOMMENDED ACTIONS:**",
            "1. **Schedule an appointment with your healthcare provider** within the next few days",
            "2. **Monitor these patterns closely** and track any changes",
            "3. **Reach out to your support network** - you don't have to face this alone",
            "",
            "**I've notified your care team** - they may reach out to check on you and provide additional support.",
            "",
            "**Support Resources:**",
            "• Your healthcare provider",
            "• National MS Society: 1-800-344-4867",
            "• MS Support groups and communities",
            "",
            "Remember, it's always better to be proactive about your health. These patterns suggest it's time to check in with your medical team. 💙"
        ])
        
        return "\n".join(response_parts)
