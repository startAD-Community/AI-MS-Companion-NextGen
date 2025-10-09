"""
Web Search Agent for AI Companion

Provides real-time web search capabilities when knowledge base
is insufficient, with intelligent search decision logic.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from .base_agent import BaseAgent, AgentResponse
from ai_companion.services.web_search_service import web_search_service

logger = logging.getLogger(__name__)


class WebSearchAgent(BaseAgent):
    """
    Web search agent for real-time information retrieval.
    
    This agent is responsible for:
    - Deciding when web search is needed
    - Formulating effective search queries
    - Filtering and ranking search results
    - Integrating web results with knowledge base
    """
    
    def __init__(self):
        super().__init__(
            agent_name="web_search",
            system_prompt=self._get_system_prompt()
        )
        
        # Search decision criteria
        self.search_triggers = [
            'latest', 'recent', 'new', '2024', '2025', 'current',
            'breaking', 'update', 'news', 'study', 'research',
            'clinical trial', 'FDA', 'approval', 'treatment'
        ]
        
        # Confidence thresholds
        self.min_confidence_threshold = 0.7
        self.web_search_confidence_threshold = 0.6
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for web search agent."""
        return """You are a Web Search Agent for MS Companion, specializing in finding real-time information when the knowledge base is insufficient.

Your responsibilities:
1. Decide when web search is needed based on query characteristics
2. Formulate effective search queries for MS-related topics
3. Filter and rank search results for relevance and credibility
4. Integrate web results with existing knowledge
5. Provide source citations and credibility assessments

SEARCH DECISION CRITERIA:
- Query contains time-sensitive keywords (latest, recent, new, 2024, 2025)
- User asks about breaking news or recent developments
- Knowledge base confidence is below threshold
- Query is about very specific or niche topics
- User explicitly requests current information

SEARCH OPTIMIZATION:
- Focus on medical and scientific sources
- Prioritize MS-specific information
- Filter out unreliable or commercial sources
- Emphasize peer-reviewed research when available
- Include multiple perspectives when appropriate

RESPONSE GUIDELINES:
- Clearly indicate when information comes from web search
- Provide source citations with credibility assessment
- Distinguish between established facts and recent developments
- Acknowledge limitations of web search results
- Maintain accuracy and reliability standards

Remember: Web search supplements but doesn't replace the knowledge base. Always prioritize accuracy over recency."""
    
    def process(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Process web search request and retrieve information.
        
        Args:
            state: Current conversation state
            
        Returns:
            AgentResponse with web search results
        """
        try:
            if not self.validate_state(state):
                return self.handle_error(
                    ValueError("Invalid state provided to web search agent"),
                    "State validation failed"
                )
            
            user_message = state.get('user_message', '')
            
            # Check if web search is needed
            if not self._should_perform_web_search(user_message, state):
                return self._handle_no_search_needed()
            
            # Perform web search
            search_results = self._perform_web_search(user_message, state)
            
            if not search_results.get('success'):
                return self._handle_search_error(search_results.get('error', 'Unknown error'))
            
            # Generate response based on search results
            response_content = self._generate_search_response(search_results, user_message)
            
            return self.create_agent_response(
                content=response_content,
                confidence=0.8,
                metadata={
                    'web_search_performed': True,
                    'search_query': search_results.get('query', ''),
                    'results_count': len(search_results.get('results', [])),
                    'search_timestamp': search_results.get('search_timestamp', ''),
                    'sources': self._extract_sources(search_results.get('results', []))
                },
                sources=self._extract_sources(search_results.get('results', [])),
                requires_followup=False
            )
            
        except Exception as e:
            logger.error(f"Error in web search agent processing: {e}")
            return self.handle_error(e, "Web search agent processing failed")
    
    def _should_perform_web_search(self, user_message: str, state: Dict[str, Any]) -> bool:
        """
        Determine if web search should be performed.
        
        Args:
            user_message: User's message
            state: Current conversation state
            
        Returns:
            True if web search should be performed
        """
        # Check if web search service is available
        if not web_search_service.is_available():
            logger.warning("Web search service not available")
            return False
        
        # Check for explicit search triggers
        message_lower = user_message.lower()
        if any(trigger in message_lower for trigger in self.search_triggers):
            logger.info("Web search triggered by time-sensitive keywords")
            return True
        
        # Check if user explicitly requests current information
        if any(phrase in message_lower for phrase in [
            'latest information', 'current research', 'recent studies',
            'what\'s new', 'breaking news', 'recent developments'
        ]):
            logger.info("Web search triggered by explicit request for current information")
            return True
        
        # Check knowledge base confidence from previous agents
        agent_responses = state.get('agent_responses', {})
        knowledge_response = agent_responses.get('knowledge', {})
        if knowledge_response.get('confidence', 1.0) < self.min_confidence_threshold:
            logger.info("Web search triggered by low knowledge base confidence")
            return True
        
        # Check if query is about very specific topics that might need current info
        specific_topics = [
            'clinical trial', 'FDA approval', 'new medication',
            'research study', 'treatment protocol', 'guidelines'
        ]
        if any(topic in message_lower for topic in specific_topics):
            logger.info("Web search triggered by specific medical topic")
            return True
        
        return False
    
    def _perform_web_search(self, user_message: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform web search based on user message.
        
        Args:
            user_message: User's message
            state: Current conversation state
            
        Returns:
            Search results dictionary
        """
        try:
            # Determine search type and optimize query
            search_type, optimized_query = self._optimize_search_query(user_message, state)
            
            # Perform search based on type
            if search_type == 'research':
                results = web_search_service.search_ms_research(optimized_query)
            elif search_type == 'treatment':
                results = web_search_service.search_treatment_info(optimized_query)
            elif search_type == 'symptom':
                results = web_search_service.search_symptom_info(optimized_query)
            elif search_type == 'news':
                results = web_search_service.search_latest_news(optimized_query)
            else:
                results = web_search_service.search(optimized_query)
            
            return results
            
        except Exception as e:
            logger.error(f"Error performing web search: {e}")
            return {
                'success': False,
                'error': str(e),
                'results': [],
                'query': user_message
            }
    
    def _optimize_search_query(self, user_message: str, state: Dict[str, Any]) -> tuple[str, str]:
        """
        Optimize search query based on context.
        
        Args:
            user_message: User's message
            state: Current conversation state
            
        Returns:
            Tuple of (search_type, optimized_query)
        """
        message_lower = user_message.lower()
        
        # Determine search type
        if any(word in message_lower for word in ['research', 'study', 'clinical trial', 'investigation']):
            search_type = 'research'
        elif any(word in message_lower for word in ['treatment', 'medication', 'therapy', 'drug']):
            search_type = 'treatment'
        elif any(word in message_lower for word in ['symptom', 'fatigue', 'pain', 'cognitive']):
            search_type = 'symptom'
        elif any(word in message_lower for word in ['news', 'update', 'latest', 'recent']):
            search_type = 'news'
        else:
            search_type = 'general'
        
        # Extract key terms from user message
        key_terms = self._extract_key_terms(user_message)
        
        # Build optimized query
        if search_type == 'research':
            optimized_query = f"multiple sclerosis {key_terms} research study clinical trial"
        elif search_type == 'treatment':
            optimized_query = f"multiple sclerosis {key_terms} treatment medication therapy"
        elif search_type == 'symptom':
            optimized_query = f"multiple sclerosis {key_terms} symptom management coping"
        elif search_type == 'news':
            optimized_query = f"multiple sclerosis {key_terms} news 2024 2025 latest update"
        else:
            optimized_query = f"multiple sclerosis {key_terms}"
        
        return search_type, optimized_query
    
    def _extract_key_terms(self, user_message: str) -> str:
        """Extract key terms from user message."""
        # Remove common words and extract meaningful terms
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
            'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'can', 'what', 'how', 'when', 'where', 'why'
        }
        
        words = user_message.lower().split()
        key_terms = [word for word in words if word not in stop_words and len(word) > 2]
        
        return ' '.join(key_terms[:5])  # Limit to 5 key terms
    
    def _generate_search_response(self, search_results: Dict[str, Any], user_message: str) -> str:
        """Generate response based on search results."""
        results = search_results.get('results', [])
        
        if not results:
            return "I searched for current information but couldn't find relevant results. The knowledge base might have the information you need, or you could try rephrasing your question."
        
        # Build response
        response_parts = [
            "🔍 **Current Information Found**\n",
            "I found some recent information that might be helpful:\n"
        ]
        
        # Add top results
        for i, result in enumerate(results[:3], 1):  # Show top 3 results
            title = result.get('title', 'Untitled')
            content = result.get('content', '')
            url = result.get('url', '')
            
            # Truncate content if too long
            if len(content) > 200:
                content = content[:200] + "..."
            
            response_parts.append(f"**{i}. {title}**")
            response_parts.append(f"{content}")
            if url:
                response_parts.append(f"Source: {url}")
            response_parts.append("")
        
        # Add disclaimer
        response_parts.append("⚠️ **Important Note:** This information is from web search and may not be as current or comprehensive as our knowledge base. Always consult with your healthcare provider for medical decisions.")
        
        return "\n".join(response_parts)
    
    def _extract_sources(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract source information from search results."""
        sources = []
        
        for result in results:
            source = {
                'title': result.get('title', ''),
                'url': result.get('url', ''),
                'relevance': result.get('relevance', 0.0),
                'type': 'web_search',
                'content_preview': result.get('content', '')[:200] + '...' if result.get('content') else ''
            }
            sources.append(source)
        
        return sources
    
    def _handle_no_search_needed(self) -> AgentResponse:
        """Handle case when web search is not needed."""
        return self.create_agent_response(
            content="The information you're looking for should be available in our knowledge base. Let me help you find it there.",
            confidence=0.8,
            metadata={
                'web_search_performed': False,
                'reason': 'Not needed based on query analysis'
            },
            requires_followup=True
        )
    
    def _handle_search_error(self, error: str) -> AgentResponse:
        """Handle web search errors."""
        return self.create_agent_response(
            content=f"I encountered an issue searching for current information: {error}. Please try rephrasing your question or check our knowledge base for the information you need.",
            confidence=0.3,
            metadata={
                'web_search_performed': False,
                'error': error
            },
            requires_followup=True
        )
    
    def search_decision_logic(self, user_message: str, knowledge_confidence: float) -> Dict[str, Any]:
        """
        Public method to determine if web search should be performed.
        
        Args:
            user_message: User's message
            knowledge_confidence: Confidence score from knowledge agent
            
        Returns:
            Decision logic results
        """
        message_lower = user_message.lower()
        
        # Check triggers
        time_sensitive = any(trigger in message_lower for trigger in self.search_triggers)
        explicit_request = any(phrase in message_lower for phrase in [
            'latest information', 'current research', 'recent studies'
        ])
        low_confidence = knowledge_confidence < self.min_confidence_threshold
        
        should_search = time_sensitive or explicit_request or low_confidence
        
        return {
            'should_search': should_search,
            'reasons': {
                'time_sensitive': time_sensitive,
                'explicit_request': explicit_request,
                'low_confidence': low_confidence
            },
            'confidence_threshold': self.min_confidence_threshold,
            'current_confidence': knowledge_confidence
        }
