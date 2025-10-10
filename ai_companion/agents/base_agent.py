"""
Base Agent Class for AI Companion

Provides common functionality, prompt templates, and error handling
for all specialized agents in the MS Companion system.
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from datetime import datetime

from ai_companion.services.llm_service import llm_service, LLMResponse

logger = logging.getLogger(__name__)


@dataclass
class AgentResponse:
    """Structured response from an agent."""
    content: str
    confidence: float
    agent_type: str
    metadata: Dict[str, Any]
    sources: Optional[List[Dict[str, Any]]] = None
    requires_followup: bool = False
    next_agent: Optional[str] = None


class BaseAgent(ABC):
    """
    Base class for all AI Companion agents.
    
    Provides common functionality including:
    - LLM service integration
    - Prompt template management
    - Error handling and logging
    - Response formatting
    """
    
    def __init__(self, agent_name: str, system_prompt: str = ""):
        """
        Initialize base agent.
        
        Args:
            agent_name: Name of the agent (e.g., 'conversation', 'knowledge')
            system_prompt: Base system prompt for this agent
        """
        self.agent_name = agent_name
        self.system_prompt = system_prompt
        self.llm_service = llm_service
        
        # Agent-specific configuration
        self.max_retries = 3
        self.timeout_seconds = 30
        self.temperature = 0.7
        
        logger.info(f"Initialized {agent_name} agent")
    
    @abstractmethod
    def process(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Process the current state and return agent response.
        
        Args:
            state: Current conversation state
            
        Returns:
            AgentResponse with processed content
        """
        pass
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """
        Generate response using LLM service.
        
        Args:
            messages: List of message dicts
            temperature: Override default temperature
            max_tokens: Override default max tokens
            **kwargs: Additional parameters
            
        Returns:
            LLMResponse from LLM service
        """
        try:
            # Add system prompt if not present
            if not any(msg.get('role') == 'system' for msg in messages):
                messages.insert(0, {
                    'role': 'system',
                    'content': self.system_prompt
                })
            
            # Set parameters
            params = {
                'temperature': temperature or self.temperature,
                **kwargs
            }
            
            if max_tokens:
                params['max_tokens'] = max_tokens
            
            return self.llm_service.generate_response(messages, **params)
            
        except Exception as e:
            logger.error(f"Error generating response in {self.agent_name} agent: {e}")
            raise
    
    def format_user_context(self, state: Dict[str, Any]) -> str:
        """
        Format user context for prompt.
        
        Args:
            state: Current conversation state
            
        Returns:
            Formatted user context string
        """
        if not state or not isinstance(state, dict):
            return "No context available."
            
        context_parts = []
        
        # Add user profile info
        user_profile = state.get('user_profile')
        if user_profile and isinstance(user_profile, dict):
            context_parts.append(f"User Profile:")
            context_parts.append(f"- Role: {user_profile.get('role', 'patient')}")
            context_parts.append(f"- MS Type: {user_profile.get('ms_type', 'Not specified')}")
            context_parts.append(f"- Language: {user_profile.get('language', 'en')}")
            daily_goals = user_profile.get('daily_goals')
            if daily_goals:
                context_parts.append(f"- Daily Goals: {daily_goals}")
        
        # Add referenced data summary
        referenced_data = state.get('referenced_data')
        if referenced_data and isinstance(referenced_data, dict):
            context_parts.append(f"\nReferenced Data:")
            
            journals = referenced_data.get('journals')
            if journals and isinstance(journals, list):
                context_parts.append(f"- {len(journals)} journal entries")
            
            symptoms = referenced_data.get('symptoms')
            if symptoms and isinstance(symptoms, list):
                context_parts.append(f"- {len(symptoms)} symptom entries")
            
            medications = referenced_data.get('medications')
            if medications and isinstance(medications, list):
                context_parts.append(f"- {len(medications)} medications")
            
            profile = referenced_data.get('profile')
            if profile:
                context_parts.append(f"- User profile data")
        
        return "\n".join(context_parts) if context_parts else "No additional context available."
    
    def format_conversation_history(self, state: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        Format conversation history for prompt.
        
        Args:
            state: Current conversation state
            
        Returns:
            List of formatted message dicts
        """
        messages = []
        
        # Add recent conversation history (last 10 messages for better context)
        conversation_history = state.get('conversation_history')
        if conversation_history and isinstance(conversation_history, list):
            history = conversation_history[-10:]  # Last 10 messages for better context
            for msg in history:
                if msg and isinstance(msg, dict):
                    messages.append({
                        'role': msg.get('role', 'user'),
                        'content': msg.get('content', '')
                    })
        
        return messages
    
    def create_agent_response(
        self,
        content: str,
        confidence: float = 0.8,
        metadata: Optional[Dict[str, Any]] = None,
        sources: Optional[List[Dict[str, Any]]] = None,
        requires_followup: bool = False,
        next_agent: Optional[str] = None
    ) -> AgentResponse:
        """
        Create standardized agent response.
        
        Args:
            content: Response content
            confidence: Confidence score (0.0-1.0)
            metadata: Additional metadata
            sources: Source citations
            requires_followup: Whether followup is needed
            next_agent: Next agent to invoke
            
        Returns:
            AgentResponse object
        """
        return AgentResponse(
            content=content,
            confidence=confidence,
            agent_type=self.agent_name,
            metadata=metadata or {},
            sources=sources,
            requires_followup=requires_followup,
            next_agent=next_agent
        )
    
    def handle_error(self, error: Exception, context: str = "") -> AgentResponse:
        """
        Handle errors gracefully.
        
        Args:
            error: Exception that occurred
            context: Additional context about the error
            
        Returns:
            Error response
        """
        logger.error(f"Error in {self.agent_name} agent: {error}")
        if context:
            logger.error(f"Context: {context}")
        
        # Return appropriate error message based on agent type
        if self.agent_name == 'safety':
            # Safety agent should never fail silently
            return self.create_agent_response(
                content="I'm experiencing technical difficulties. Please contact emergency services if you need immediate help.",
                confidence=0.0,
                metadata={'error': str(error), 'context': context}
            )
        else:
            return self.create_agent_response(
                content="I'm having trouble processing your request right now. Please try again or rephrase your question.",
                confidence=0.0,
                metadata={'error': str(error), 'context': context}
            )
    
    def validate_state(self, state: Dict[str, Any]) -> bool:
        """
        Validate that state contains required information.
        
        Args:
            state: State to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not state or not isinstance(state, dict):
            logger.warning("State is None or not a dictionary")
            return False
            
        required_fields = ['user_message', 'user_id']
        
        for field in required_fields:
            if field not in state or state[field] is None:
                logger.warning(f"Missing or None required field '{field}' in state")
                return False
        
        return True
    
    def extract_intent(self, message: str) -> Dict[str, Any]:
        """
        Extract user intent from message.
        
        Args:
            message: User message
            
        Returns:
            Dict with intent information
        """
        if not message or not isinstance(message, str):
            return {
                'primary_intent': 'general',
                'intents': {},
                'confidence': 0.0
            }
            
        message_lower = message.lower()
        
        # Common intent patterns
        intents = {
            'greeting': any(word in message_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon']),
            'question': message.endswith('?') or any(word in message_lower for word in ['what', 'how', 'why', 'when', 'where', 'can you']),
            'help_request': any(word in message_lower for word in ['help', 'assist', 'support', 'guidance']),
            'symptom_report': any(word in message_lower for word in ['symptom', 'pain', 'fatigue', 'numbness', 'weakness']),
            'medication_question': any(word in message_lower for word in ['medication', 'drug', 'pill', 'injection', 'treatment']),
            'emotional_support': any(word in message_lower for word in ['sad', 'depressed', 'anxious', 'worried', 'scared', 'frustrated']),
            'crisis': any(word in message_lower for word in ['suicide', 'kill myself', 'end it all', 'not worth living']),
            'motivation': any(word in message_lower for word in ['motivate', 'encourage', 'inspire', 'positive']),
            'routine_advice': any(word in message_lower for word in ['routine', 'schedule', 'daily', 'exercise', 'sleep']),
            'knowledge_query': any(word in message_lower for word in ['what is', 'explain', 'tell me about', 'information'])
        }
        
        # Determine primary intent
        primary_intent = max(intents.items(), key=lambda x: x[1])[0] if any(intents.values()) else 'general'
        
        return {
            'primary_intent': primary_intent,
            'intents': intents,
            'confidence': max(intents.values()) if any(intents.values()) else 0.0
        }
    
    def get_agent_info(self) -> Dict[str, Any]:
        """Get information about this agent."""
        return {
            'name': self.agent_name,
            'description': self.__doc__ or f"{self.agent_name} agent for MS Companion",
            'max_retries': self.max_retries,
            'timeout_seconds': self.timeout_seconds,
            'temperature': self.temperature
        }
