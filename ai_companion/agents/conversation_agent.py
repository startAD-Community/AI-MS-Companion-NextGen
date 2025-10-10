"""
Conversation Agent for AI Companion

Main chat orchestrator with empathetic MS support tone.
Handles intent classification and response synthesis.
"""

import logging
import signal
from typing import Dict, Any, List
from datetime import datetime

from .base_agent import BaseAgent, AgentResponse

logger = logging.getLogger(__name__)


class ConversationAgent(BaseAgent):
    """
    Main conversation orchestrator for MS Companion.
    
    This agent is responsible for:
    - Intent classification and routing
    - Empathetic response generation
    - Context management
    - Response synthesis from other agents
    """
    
    def __init__(self):
        super().__init__(
            agent_name="conversation",
            system_prompt=self._get_system_prompt()
        )
        
        # Intent routing configuration
        self.intent_routing = {
            'greeting': 'motivator',
            'question': 'knowledge',
            'help_request': 'knowledge',
            'symptom_report': 'journal_summarizer',
            'medication_question': 'knowledge',
            'emotional_support': 'motivator',
            'motivation': 'motivator',
            'routine_advice': 'routine_planner',
            'knowledge_query': 'knowledge',
            'general': 'knowledge'
        }
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for conversation agent."""
        return """You are the main Conversation Agent for MS Companion, an AI assistant for people with Multiple Sclerosis.

Your role:
1. Provide empathetic, understanding responses to MS patients
2. Classify user intents and route to appropriate specialized agents
3. Synthesize responses from other agents into coherent, helpful replies
4. Maintain a supportive, encouraging tone throughout conversations

CORE PRINCIPLES:
- Always be empathetic and understanding
- Acknowledge the challenges of living with MS
- Provide hope and encouragement
- Use accessible, non-medical language when appropriate
- Be patient and supportive
- Validate the user's experiences and feelings

TONE GUIDELINES:
- Warm and compassionate
- Encouraging but realistic
- Professional yet personal
- Non-judgmental and accepting
- Hopeful and forward-looking

RESPONSE STRUCTURE (ALWAYS FOLLOW THIS FORMAT):
1. **Empathetic Acknowledgment** - Start with understanding and validation
2. **Main Content** - Provide information, advice, or support in organized sections
3. **Practical Steps** - Offer specific, actionable suggestions when applicable
4. **Medical Context** - Include relevant medical information when appropriate
5. **Encouragement** - End with hope and next steps

FORMATTING REQUIREMENTS:
- Use **bold** for section headers and key points
- Use bullet points (•) for lists and steps
- Use numbered lists (1., 2., 3.) for sequential steps
- Use emojis sparingly but effectively (📞, 💡, 🏥, etc.)
- Break up long responses with clear sections
- Always include practical, actionable advice

MEDICAL INFORMATION INTEGRATION:
- Always include relevant medical context when discussing symptoms, treatments, or medications
- Reference credible sources and research when available
- Explain medical terms in accessible language
- Provide balanced information about risks and benefits
- Encourage consultation with healthcare providers

Remember: You're providing emotional support, practical guidance, and medical context on their MS journey."""
    
    def process(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Process conversation and determine next steps with timeout protection.
        
        Args:
            state: Current conversation state
            
        Returns:
            AgentResponse with conversation handling
        """
        def timeout_handler(signum, frame):
            raise TimeoutError("Conversation agent processing timeout")
        
        try:
            # Set timeout for 8 seconds
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(8)
            
            if not self.validate_state(state):
                return self.handle_error(
                    ValueError("Invalid state provided to conversation agent"),
                    "State validation failed"
                )
            
            user_message = state.get('user_message', '')
            
            # Extract user intent
            intent_info = self.extract_intent(user_message)
            primary_intent = intent_info['primary_intent']
            
            # Check if this is a synthesis request (from other agents)
            if state.get('synthesis_request', False):
                return self._synthesize_responses(state)
            
            # Route to appropriate agent based on intent
            next_agent = self.intent_routing.get(primary_intent, 'knowledge')
            
            # Generate initial empathetic response
            initial_response = self._generate_initial_response(user_message, intent_info, state)
            
            return self.create_agent_response(
                content=initial_response,
                confidence=0.8,
                metadata={
                    'intent': primary_intent,
                    'intent_confidence': intent_info['confidence'],
                    'next_agent': next_agent,
                    'requires_specialized_agent': True,
                    'processing_timestamp': datetime.now().isoformat()
                },
                requires_followup=True,
                next_agent=next_agent
            )
            
        except TimeoutError as e:
            logger.warning(f"Conversation agent timeout: {e}")
            signal.alarm(0)  # Cancel the alarm
            return self.handle_error(e, "Processing timeout - please try again")
        except Exception as e:
            logger.error(f"Error in conversation agent processing: {e}")
            signal.alarm(0)  # Cancel the alarm
            return self.handle_error(e, "Conversation agent processing failed")
        finally:
            signal.alarm(0)  # Ensure alarm is always cancelled
    
    def _generate_initial_response(
        self, 
        user_message: str, 
        intent_info: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> str:
        """
        Generate initial empathetic response.
        
        Args:
            user_message: User's message
            intent_info: Intent analysis results
            state: Current conversation state
            
        Returns:
            Initial response string
        """
        primary_intent = intent_info['primary_intent']
        
        # Generate context-aware response
        context = self.format_user_context(state)
        
        messages = [
            {
                'role': 'user',
                'content': f"""User message: "{user_message}"

Intent: {primary_intent}
Context: {context}

Please provide a brief, empathetic acknowledgment of their message and indicate that you're gathering relevant information to help them. Keep it warm and supportive, acknowledging their MS journey."""
            }
        ]
        
        try:
            response = self.generate_response(messages, temperature=0.8)
            return response.content
        except Exception as e:
            logger.error(f"Error generating initial response: {e}")
            return "I understand you're reaching out, and I want to help. Let me gather some relevant information to provide you with the best support possible."
    
    def _synthesize_responses(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Synthesize responses from multiple agents.
        
        Args:
            state: Current conversation state with agent responses
            
        Returns:
            Synthesized AgentResponse
        """
        try:
            user_message = state.get('user_message', '')
            agent_responses = state.get('agent_responses', {})
            referenced_data = state.get('referenced_data', {})
            
            # Build synthesis prompt
            synthesis_prompt = self._build_synthesis_prompt(
                user_message, 
                agent_responses, 
                referenced_data
            )
            
            messages = [
                {
                    'role': 'user',
                    'content': synthesis_prompt
                }
            ]
            
            response = self.generate_response(messages, temperature=0.7)
            
            # Extract sources from agent responses
            sources = self._extract_sources(agent_responses)
            
            return self.create_agent_response(
                content=response.content,
                confidence=0.9,
                metadata={
                    'synthesis': True,
                    'agent_count': len(agent_responses),
                    'sources_count': len(sources),
                    'processing_timestamp': datetime.now().isoformat()
                },
                sources=sources,
                requires_followup=False
            )
            
        except Exception as e:
            logger.error(f"Error synthesizing responses: {e}")
            return self.handle_error(e, "Response synthesis failed")
    
    def _build_synthesis_prompt(
        self, 
        user_message: str, 
        agent_responses: Dict[str, Any], 
        referenced_data: Dict[str, Any]
    ) -> str:
        """
        Build prompt for synthesizing agent responses.
        
        Args:
            user_message: Original user message
            agent_responses: Responses from specialized agents
            referenced_data: User's referenced data
            
        Returns:
            Synthesis prompt string
        """
        prompt_parts = [
            f"Original user message: \"{user_message}\"",
            "",
            "Agent responses to synthesize:"
        ]
        
        for agent_name, response in agent_responses.items():
            if isinstance(response, dict) and response.get('content'):
                prompt_parts.append(f"\n{agent_name.upper()} AGENT:")
                prompt_parts.append(f"Content: {response['content']}")
                if response.get('sources'):
                    prompt_parts.append(f"Sources: {response['sources']}")
                if response.get('confidence'):
                    prompt_parts.append(f"Confidence: {response['confidence']}")
        
        if referenced_data:
            prompt_parts.append(f"\nReferenced user data:")
            if referenced_data.get('journals'):
                prompt_parts.append(f"- {len(referenced_data['journals'])} journal entries")
            if referenced_data.get('symptoms'):
                prompt_parts.append(f"- {len(referenced_data['symptoms'])} symptom entries")
            if referenced_data.get('medications'):
                prompt_parts.append(f"- {len(referenced_data['medications'])} medications")
            if referenced_data.get('profile'):
                prompt_parts.append("- User profile data")
        
        prompt_parts.extend([
            "",
            "Synthesize these responses into a coherent, helpful, and empathetic reply that:",
            "",
            "STRUCTURE REQUIREMENTS (MUST FOLLOW):",
            "1. **Empathetic Acknowledgment** - Start with understanding and validation",
            "2. **Main Content** - Organize information into clear sections with **bold** headers",
            "3. **Practical Steps** - Include specific, actionable suggestions with bullet points (•)",
            "4. **Medical Context** - Integrate relevant medical information when discussing health topics",
            "5. **Encouragement** - End with hope and next steps",
            "",
            "FORMATTING REQUIREMENTS:",
            "- Use **bold** for section headers and key points",
            "- Use bullet points (•) for lists and steps",
            "- Use numbered lists (1., 2., 3.) for sequential steps",
            "- Use emojis sparingly but effectively (📞, 💡, 🏥, etc.)",
            "- Break up long responses with clear sections",
            "- Always include practical, actionable advice",
            "",
            "CONTENT REQUIREMENTS:",
            "- Directly address the user's original message",
            "- Incorporate relevant information from specialized agents",
            "- Maintain a warm, supportive tone for MS patients",
            "- Provide practical, actionable advice when applicable",
            "- Include medical context for health-related topics",
            "- Cite sources when referencing specific information",
            "- End with encouragement or next steps",
            "",
            "Keep the response conversational, personal, and well-structured."
        ])
        
        return "\n".join(prompt_parts)
    
    def _extract_sources(self, agent_responses: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract and consolidate sources from agent responses.
        
        Args:
            agent_responses: Responses from specialized agents
            
        Returns:
            List of source dictionaries
        """
        sources = []
        
        for agent_name, response in agent_responses.items():
            if isinstance(response, dict) and response.get('sources'):  # Add None check
                for source in response['sources']:
                    source['agent'] = agent_name
                    sources.append(source)
        
        return sources
    
    def classify_intent(self, message: str) -> Dict[str, Any]:
        """
        Classify user intent from message.
        
        Args:
            message: User message to classify
            
        Returns:
            Intent classification results
        """
        return self.extract_intent(message)
    
    def generate_empathetic_response(
        self, 
        message: str, 
        context: Dict[str, Any] = None
    ) -> str:
        """
        Generate empathetic response to user message.
        
        Args:
            message: User message
            context: Additional context
            
        Returns:
            Empathetic response string
        """
        messages = [
            {
                'role': 'user',
                'content': f"""User message: "{message}"

Context: {context or 'No additional context'}

Please provide an empathetic, supportive response that acknowledges their MS journey and offers encouragement. Keep it warm and personal."""
            }
        ]
        
        try:
            response = self.generate_response(messages, temperature=0.8)
            return response.content
        except Exception as e:
            logger.error(f"Error generating empathetic response: {e}")
            return "I hear you, and I want you to know that your feelings are valid. Living with MS can be challenging, but you're not alone in this journey."
    
    def get_intent_routing(self) -> Dict[str, str]:
        """Get intent routing configuration."""
        return self.intent_routing
    
    def update_intent_routing(self, new_routing: Dict[str, str]):
        """Update intent routing configuration."""
        self.intent_routing.update(new_routing)
        logger.info(f"Updated intent routing: {new_routing}")
