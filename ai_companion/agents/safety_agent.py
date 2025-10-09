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
    
    def _handle_crisis_response(
        self, 
        crisis_assessment: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> AgentResponse:
        """
        Handle crisis situation with appropriate response.
        
        Args:
            crisis_assessment: Crisis assessment results
            state: Current conversation state
            
        Returns:
            AgentResponse with crisis resources
        """
        risk_level = crisis_assessment['risk_level']
        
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
                'requires_immediate_attention': True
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
