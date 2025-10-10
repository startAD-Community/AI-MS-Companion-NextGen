"""
Knowledge Agent for AI Companion

Provides RAG-based MS knowledge retrieval with vector search and source citation.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from .base_agent import BaseAgent, AgentResponse
from ai_companion.services.vector_store import vector_store

logger = logging.getLogger(__name__)


class KnowledgeAgent(BaseAgent):
    """
    Knowledge agent for MS information retrieval.
    
    This agent is responsible for:
    - RAG-based knowledge retrieval
    - Vector similarity search
    - Source citation and credibility
    - Confidence scoring
    """
    
    def __init__(self):
        super().__init__(
            agent_name="knowledge",
            system_prompt=self._get_system_prompt()
        )
        
        # Search configuration
        self.default_top_k = 5
        self.min_similarity_threshold = 0.3
        self.max_sources = 3
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for knowledge agent."""
        return """You are a Knowledge Agent for MS Companion, specializing in providing accurate, evidence-based information about Multiple Sclerosis.

Your responsibilities:
1. Retrieve relevant MS information from the knowledge base
2. Provide accurate, up-to-date information about MS symptoms, treatments, and management
3. Cite sources appropriately
4. Distinguish between general information and personalized advice
5. Maintain medical accuracy while being accessible

RESPONSE GUIDELINES:
- Always base responses on retrieved knowledge
- Cite sources when providing specific information
- Use accessible language while maintaining accuracy
- Distinguish between general MS information and personalized medical advice
- Encourage users to consult healthcare providers for medical decisions
- Provide practical, actionable information when possible

MEDICAL INFORMATION INTEGRATION:
- Always include relevant medical context when discussing symptoms, treatments, or medications
- Explain medical terms in accessible language
- Provide balanced information about risks and benefits
- Reference credible sources and research when available
- Include practical implications of medical information

SOURCE CITATION FORMAT:
- Include source name and type (e.g., "According to the National MS Society...")
- Mention when information is from medical literature or clinical guidelines
- Be transparent about the reliability of sources
- Use **bold** formatting for source citations

RESPONSE STRUCTURE:
- Start with key medical facts and context
- Provide practical implications and applications
- Include specific, actionable advice
- End with encouragement to consult healthcare providers

Remember: You provide information and education, not medical diagnosis or treatment recommendations."""
    
    def process(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Process knowledge query and retrieve relevant information.
        
        Args:
            state: Current conversation state
            
        Returns:
            AgentResponse with knowledge information
        """
        try:
            if not self.validate_state(state):
                return self.handle_error(
                    ValueError("Invalid state provided to knowledge agent"),
                    "State validation failed"
                )
            
            user_message = state.get('user_message', '')
            
            # Extract search query from user message
            search_query = self._extract_search_query(user_message, state)
            
            # Search knowledge base
            search_results = self._search_knowledge_base(search_query)
            
            if not search_results:
                return self._handle_no_results(search_query, state)
            
            # Generate response based on search results
            response_content = self._generate_knowledge_response(
                search_query, 
                search_results, 
                state
            )
            
            # Extract sources for citation
            sources = self._extract_sources(search_results)
            
            return self.create_agent_response(
                content=response_content,
                confidence=self._calculate_confidence(search_results),
                metadata={
                    'search_query': search_query,
                    'results_count': len(search_results),
                    'sources_count': len(sources),
                    'search_timestamp': datetime.now().isoformat()
                },
                sources=sources,
                requires_followup=False
            )
            
        except Exception as e:
            logger.error(f"Error in knowledge agent processing: {e}")
            return self.handle_error(e, "Knowledge agent processing failed")
    
    def _extract_search_query(self, user_message: str, state: Dict[str, Any]) -> str:
        """
        Extract search query from user message.
        
        Args:
            user_message: User's message
            state: Current conversation state
            
        Returns:
            Search query string
        """
        # Use the full message as search query for now
        # Could be enhanced with query extraction logic
        return user_message
    
    def _search_knowledge_base(self, query: str) -> List[Dict[str, Any]]:
        """
        Search the knowledge base for relevant information.
        
        Args:
            query: Search query
            
        Returns:
            List of search results
        """
        try:
            results = vector_store.search(
                query=query,
                top_k=self.default_top_k,
                min_similarity=self.min_similarity_threshold
            )
            
            # Filter and rank results
            filtered_results = [
                result for result in results 
                if result['similarity'] >= self.min_similarity_threshold
            ]
            
            return filtered_results[:self.max_sources]
            
        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return []
    
    def _generate_knowledge_response(
        self, 
        query: str, 
        search_results: List[Dict[str, Any]], 
        state: Dict[str, Any]
    ) -> str:
        """
        Generate response based on search results.
        
        Args:
            query: Original search query
            search_results: Retrieved knowledge
            state: Current conversation state
            
        Returns:
            Generated response string
        """
        # Build context from search results
        context_parts = []
        for i, result in enumerate(search_results, 1):
            context_parts.append(f"Source {i}: {result['content']}")
            if result.get('metadata', {}).get('source'):
                context_parts.append(f"Source: {result['metadata']['source']}")
            context_parts.append("")
        
        context = "\n".join(context_parts)
        
        # Generate response
        messages = [
            {
                'role': 'user',
                'content': f"""User question: "{query}"

Relevant information from knowledge base:
{context}

Please provide a helpful, accurate response based on this information. Include appropriate source citations and maintain an empathetic, supportive tone for someone with MS."""
            }
        ]
        
        try:
            response = self.generate_response(messages, temperature=0.7)
            return response.content
        except Exception as e:
            logger.error(f"Error generating knowledge response: {e}")
            return "I found some relevant information, but I'm having trouble processing it right now. Please try rephrasing your question."
    
    def _extract_sources(self, search_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Extract source information from search results.
        
        Args:
            search_results: Search results from vector store
            
        Returns:
            List of source dictionaries
        """
        sources = []
        
        for result in search_results:
            metadata = result.get('metadata', {})
            source = {
                'title': metadata.get('title', 'MS Knowledge Base'),
                'source': metadata.get('source', 'MS Companion Knowledge Base'),
                'category': metadata.get('category', 'general'),
                'similarity': result.get('similarity', 0.0),
                'content_preview': result.get('content', '')[:200] + '...'
            }
            sources.append(source)
        
        return sources
    
    def _calculate_confidence(self, search_results: List[Dict[str, Any]]) -> float:
        """
        Calculate confidence score based on search results.
        
        Args:
            search_results: Search results from vector store
            
        Returns:
            Confidence score (0.0-1.0)
        """
        if not search_results:
            return 0.0
        
        # Base confidence on similarity scores
        avg_similarity = sum(result.get('similarity', 0.0) for result in search_results) / len(search_results)
        
        # Adjust based on number of results
        result_count_factor = min(len(search_results) / self.max_sources, 1.0)
        
        # Combine factors
        confidence = (avg_similarity * 0.7) + (result_count_factor * 0.3)
        
        return min(confidence, 1.0)
    
    def _handle_no_results(self, query: str, state: Dict[str, Any]) -> AgentResponse:
        """
        Handle case when no relevant results are found.
        
        Args:
            query: Search query
            state: Current conversation state
            
        Returns:
            AgentResponse for no results
        """
        response_content = f"""I couldn't find specific information about "{query}" in my knowledge base. 

This could mean:
- The topic might be very specific or recent
- I might need more context to help you better
- The information might be better addressed by your healthcare team

Could you try rephrasing your question or providing more details? I'm here to help with MS-related questions about symptoms, treatments, lifestyle management, and general information.

For urgent medical concerns, please contact your healthcare provider or emergency services."""
        
        return self.create_agent_response(
            content=response_content,
            confidence=0.1,
            metadata={
                'search_query': query,
                'results_count': 0,
                'no_results': True,
                'search_timestamp': datetime.now().isoformat()
            },
            requires_followup=True
        )
    
    def search_by_category(self, query: str, category: str) -> List[Dict[str, Any]]:
        """
        Search knowledge base by specific category.
        
        Args:
            query: Search query
            category: Knowledge category to search
            
        Returns:
            List of search results
        """
        try:
            return vector_store.search_by_category(
                query=query,
                category=category,
                top_k=self.default_top_k
            )
        except Exception as e:
            logger.error(f"Error searching by category {category}: {e}")
            return []
    
    def get_knowledge_categories(self) -> List[str]:
        """
        Get available knowledge categories.
        
        Returns:
            List of category names
        """
        try:
            stats = vector_store.get_collection_stats()
            # This would need to be implemented in vector_store
            # For now, return known categories
            return [
                'basics', 'types', 'symptoms', 'diagnosis', 'treatments',
                'lifestyle', 'prognosis', 'research', 'pregnancy', 'employment',
                'fatigue', 'cognitive', 'emotional', 'relationships', 'stress',
                'adaptation', 'wellness', 'dmt_injectable', 'dmt_oral', 'dmt_infusion',
                'symptom_fatigue', 'symptom_spasticity', 'symptom_pain',
                'symptom_bladder', 'symptom_depression', 'supplements',
                'steroids', 'crisis', 'ms_emergency', 'medication_emergency',
                'caregiver_emergency', 'hospital_emergency', 'weather_emergency',
                'financial_emergency', 'technology_emergency'
            ]
        except Exception as e:
            logger.error(f"Error getting knowledge categories: {e}")
            return []
    
    def get_agent_info(self) -> Dict[str, Any]:
        """Get information about this agent."""
        base_info = super().get_agent_info()
        base_info.update({
            'default_top_k': self.default_top_k,
            'min_similarity_threshold': self.min_similarity_threshold,
            'max_sources': self.max_sources,
            'available_categories': self.get_knowledge_categories()
        })
        return base_info
