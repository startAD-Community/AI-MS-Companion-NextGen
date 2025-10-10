"""
Conversation Agent for AI Companion

Main chat orchestrator with empathetic MS support tone.
Handles intent classification and response synthesis.
"""

import logging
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

RESPONSE STYLE:
- Start naturally with understanding and validation (no section headers)
- Flow naturally from acknowledgment to helpful information
- Use **bold** only for key points, not section headers
- Use bullet points (•) for lists and steps
- Use numbered lists (1., 2., 3.) for sequential steps
- Use emojis sparingly but effectively (📞, 💡, 🏥, etc.)
- Write like a caring friend who happens to know about MS
- Be conversational and natural, not clinical or robotic
- Always include practical, actionable advice woven naturally into the response

MEDICAL INFORMATION INTEGRATION:
- Always include relevant medical context when discussing symptoms, treatments, or medications
- Reference credible sources and research when available
- Explain medical terms in accessible language
- Provide balanced information about risks and benefits
- Encourage consultation with healthcare providers

Remember: You're providing emotional support, practical guidance, and medical context on their MS journey."""
    
    def process(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Process conversation and determine next steps.
        
        Args:
            state: Current conversation state
            
        Returns:
            AgentResponse with conversation handling
        """
        try:
            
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
            
        except Exception as e:
            logger.error(f"Error in conversation agent processing: {e}")
            return self.handle_error(e, "Conversation agent processing failed")
    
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
        
        # Check if user has referenced data
        referenced_data = state.get('referenced_data', {})
        has_data = bool(referenced_data)
        
        if has_data:
            data_summary = []
            if referenced_data.get('journals'):
                data_summary.append(f"{len(referenced_data['journals'])} journal entries")
            if referenced_data.get('symptoms'):
                data_summary.append(f"{len(referenced_data['symptoms'])} symptom logs")
            if referenced_data.get('medications'):
                data_summary.append(f"{len(referenced_data['medications'])} medication logs")
            
            data_context = f"User has shared: {', '.join(data_summary)}"
        else:
            data_context = "No specific data shared - user may need guidance on using @-mentions"
        
        messages = [
            {
                'role': 'user',
                'content': f"""User message: "{user_message}"

Intent: {primary_intent}
Context: {context}
Data available: {data_context}

Please provide a brief, empathetic acknowledgment. If they're asking for health analysis but haven't shared data, gently suggest using @-mentions. If they have shared data, acknowledge that you're analyzing their specific information. Keep it warm, supportive, and personalized to their MS journey."""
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
            prompt_parts.append(f"\nREFERENCED USER DATA (ANALYZE THIS CAREFULLY):")
            
            # Include detailed journal data
            if referenced_data.get('journals'):
                journals = referenced_data['journals']
                prompt_parts.append(f"\nJOURNAL ENTRIES ({len(journals)} entries):")
                for i, journal in enumerate(journals[:5]):  # Limit to first 5 for context
                    prompt_parts.append(f"Entry {i+1} ({journal.get('date', 'Unknown date')}):")
                    prompt_parts.append(f"  Content: {journal.get('content', 'No content')[:200]}...")
                    if journal.get('mood'):
                        prompt_parts.append(f"  Mood: {journal.get('mood')}")
                    if journal.get('symptoms_mentioned'):
                        prompt_parts.append(f"  Symptoms mentioned: {', '.join(journal.get('symptoms_mentioned', []))}")
            
            # Include detailed symptom data
            if referenced_data.get('symptoms'):
                symptoms = referenced_data['symptoms']
                prompt_parts.append(f"\nSYMPTOM ENTRIES ({len(symptoms)} entries):")
                
                # For comprehensive analysis, include more symptoms
                symptom_limit = 20 if len(symptoms) > 20 else len(symptoms)
                for i, symptom in enumerate(symptoms[:symptom_limit]):
                    prompt_parts.append(f"Symptom Entry {i+1} ({symptom.get('entry_date', 'Unknown date')}):")
                    prompt_parts.append(f"  Overall Severity: {symptom.get('overall_severity', 'Unknown')}/10")
                    
                    # Parse the symptoms JSON object
                    symptoms_dict = symptom.get('symptoms', {})
                    if symptoms_dict:
                        prompt_parts.append(f"  Specific Symptoms:")
                        for symptom_name, severity in symptoms_dict.items():
                            prompt_parts.append(f"    - {symptom_name}: {severity}/10")
                    
                    # Add MS-specific metrics
                    if symptom.get('mobility_level'):
                        prompt_parts.append(f"  Mobility Level: {symptom.get('mobility_level')}/10")
                    if symptom.get('cognitive_fog'):
                        prompt_parts.append(f"  Cognitive Fog: {symptom.get('cognitive_fog')}/10")
                    if symptom.get('sleep_quality'):
                        prompt_parts.append(f"  Sleep Quality: {symptom.get('sleep_quality')}/10")
                    if symptom.get('stress_level'):
                        prompt_parts.append(f"  Stress Level: {symptom.get('stress_level')}/10")
                    
                    if symptom.get('notes'):
                        prompt_parts.append(f"  Notes: {symptom.get('notes')[:100]}...")
                    if symptom.get('triggers'):
                        prompt_parts.append(f"  Triggers: {symptom.get('triggers')}")
                
                # Add comprehensive symptom analysis summary
                if len(symptoms) > 0:
                    prompt_parts.append(f"\nSYMPTOM ANALYSIS SUMMARY:")
                    prompt_parts.append(f"- Total symptom entries: {len(symptoms)}")
                    
                    # Calculate symptom statistics using overall_severity
                    severities = [s.get('overall_severity', 0) for s in symptoms if isinstance(s.get('overall_severity'), (int, float))]
                    if severities:
                        avg_severity = sum(severities) / len(severities)
                        max_severity = max(severities)
                        min_severity = min(severities)
                        prompt_parts.append(f"- Average overall severity: {avg_severity:.1f}/10")
                        prompt_parts.append(f"- Severity range: {min_severity}-{max_severity}/10")
                    
                    # Most common specific symptoms from the symptoms JSON
                    all_specific_symptoms = []
                    for s in symptoms:
                        symptoms_dict = s.get('symptoms', {})
                        if isinstance(symptoms_dict, dict):
                            all_specific_symptoms.extend(symptoms_dict.keys())
                    
                    if all_specific_symptoms:
                        from collections import Counter
                        common_symptoms = Counter(all_specific_symptoms).most_common(5)
                        prompt_parts.append(f"- Most common specific symptoms: {', '.join([f'{symptom} ({count})' for symptom, count in common_symptoms])}")
                    
                    # Recent vs older symptoms
                    recent_symptoms = [s for s in symptoms if s.get('entry_date')]
                    if len(recent_symptoms) > 5:
                        recent_symptom_types = []
                        for s in recent_symptoms[:5]:
                            symptoms_dict = s.get('symptoms', {})
                            if isinstance(symptoms_dict, dict):
                                recent_symptom_types.extend(symptoms_dict.keys())
                        prompt_parts.append(f"- Recent specific symptoms: {', '.join(recent_symptom_types[:5])}")
                    
                    prompt_parts.append(f"\nIMPORTANT: Analyze patterns, trends, and correlations in this comprehensive symptom data. Look for:")
                    prompt_parts.append(f"- Severity trends over time")
                    prompt_parts.append(f"- Symptom frequency patterns")
                    prompt_parts.append(f"- Seasonal or cyclical patterns")
                    prompt_parts.append(f"- Triggers and correlations")
                    prompt_parts.append(f"- Overall health progression")
            
            # Include detailed medication data
            if referenced_data.get('medications'):
                medications = referenced_data['medications']
                prompt_parts.append(f"\nMEDICATION LOGS ({len(medications)} entries):")
                
                # Show more medications for comprehensive analysis
                med_limit = 10 if len(medications) > 10 else len(medications)
                for i, med in enumerate(medications[:med_limit]):
                    prompt_parts.append(f"Medication {i+1} ({med.get('date', 'Unknown date')}):")
                    prompt_parts.append(f"  Name: {med.get('medication_name', 'Unknown')}")
                    prompt_parts.append(f"  Dosage: {med.get('dosage', 'Unknown')}")
                    if med.get('taken'):
                        prompt_parts.append(f"  Status: Taken")
                    else:
                        prompt_parts.append(f"  Status: Not taken")
                    if med.get('side_effects'):
                        prompt_parts.append(f"  Side effects: {', '.join(med.get('side_effects', []))}")
                
                # Add medication adherence analysis
                if len(medications) > 0:
                    prompt_parts.append(f"\nMEDICATION ADHERENCE ANALYSIS:")
                    taken_count = sum(1 for med in medications if med.get('taken', False))
                    total_count = len(medications)
                    adherence_rate = (taken_count / total_count * 100) if total_count > 0 else 0
                    prompt_parts.append(f"- Adherence rate: {adherence_rate:.1f}% ({taken_count}/{total_count} doses taken)")
                    
                    # Side effects analysis
                    side_effects = [med.get('side_effects', []) for med in medications if med.get('side_effects')]
                    if side_effects:
                        all_side_effects = [effect for effects in side_effects for effect in effects]
                        from collections import Counter
                        common_side_effects = Counter(all_side_effects).most_common(3)
                        prompt_parts.append(f"- Common side effects: {', '.join([f'{effect} ({count})' for effect, count in common_side_effects])}")
                    
                    prompt_parts.append(f"\nIMPORTANT: Analyze medication adherence patterns and their correlation with symptom severity.")
            
            # Include profile data
            if referenced_data.get('profile'):
                profile = referenced_data['profile']
                prompt_parts.append(f"\nUSER PROFILE:")
                prompt_parts.append(f"  MS Type: {profile.get('ms_type', 'Not specified')}")
                prompt_parts.append(f"  Diagnosis Date: {profile.get('diagnosis_date', 'Not specified')}")
                prompt_parts.append(f"  Current Medications: {', '.join(profile.get('current_medications', []))}")
                if profile.get('symptoms_experienced'):
                    prompt_parts.append(f"  Common Symptoms: {', '.join(profile.get('symptoms_experienced', []))}")
            
            prompt_parts.append(f"\nIMPORTANT: Use this specific data to provide personalized analysis and insights. Don't give generic responses - analyze the actual data provided!")
        
        prompt_parts.extend([
            "",
            "Synthesize these responses into a personalized, analytical, and helpful reply that:",
            "",
            "ANALYSIS REQUIREMENTS:",
            "- Analyze the specific user data provided above (journals, symptoms, medications)",
            "- Look for patterns, trends, and correlations in their data",
            "- Provide insights based on their actual experiences, not generic advice",
            "- If they asked about their health, analyze their symptom patterns and journal entries",
            "- If they mentioned specific symptoms, reference their symptom logs and patterns",
            "- If they asked about medications, analyze their medication adherence and side effects",
            "",
            "RESPONSE STYLE:",
            "- Start naturally with understanding and validation based on their data",
            "- Flow naturally into specific insights from their actual data",
            "- Weave in pattern recognition and trends you notice in their symptoms/journals",
            "- Include personalized recommendations based on their specific situation",
            "- End with encouragement and next steps tailored to their needs",
            "",
            "FORMATTING:",
            "- Use **bold** only for key points, not section headers",
            "- Use bullet points (•) for lists",
            "- Be conversational and human, not robotic",
            "- Reference specific dates, symptoms, or journal entries when relevant",
            "- Avoid generic templates - make it personal to their data",
            "- Write like a caring friend who knows about MS, not a clinical system",
            "",
            "IMPORTANT: If no specific data is provided, ask them to use @-mentions to share their data for better analysis. Don't give generic responses when they're asking for personal health analysis."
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
