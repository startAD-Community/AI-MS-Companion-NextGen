"""
Web Search Service for AI Companion

Provides real-time web search capabilities using Tavily API
for when the knowledge base is insufficient.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import requests
import json

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class WebSearchService:
    """
    Web search service using Tavily API.
    
    This service provides:
    - Real-time web search capabilities
    - Query formulation and optimization
    - Result filtering and ranking
    - Caching for performance
    - MS-specific search optimization
    """
    
    def __init__(self):
        self.api_key = settings.TAVILY_API_KEY
        self.base_url = "https://api.tavily.com"
        self.cache_timeout = 3600 * 24  # 24 hours
        self.max_results = 5
        
        if not self.api_key:
            logger.warning("TAVILY_API_KEY not configured")
    
    def search(
        self,
        query: str,
        max_results: int = 5,
        use_cache: bool = True,
        ms_specific: bool = True
    ) -> Dict[str, Any]:
        """
        Perform web search using Tavily API.
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            use_cache: Whether to use cached results
            ms_specific: Whether to optimize for MS-related content
            
        Returns:
            Search results dictionary
        """
        try:
            # Check cache first
            if use_cache:
                cached_result = self._get_cached_result(query)
                if cached_result:
                    logger.info(f"Returning cached search results for: {query}")
                    return cached_result
            
            # Optimize query for MS content if requested
            if ms_specific:
                query = self._optimize_query_for_ms(query)
            
            # Perform search
            results = self._perform_search(query, max_results)
            
            # Cache results
            if use_cache and results.get('success'):
                self._cache_result(query, results)
            
            return results
            
        except Exception as e:
            logger.error(f"Error performing web search: {e}")
            return {
                'success': False,
                'error': str(e),
                'results': [],
                'query': query
            }
    
    def _perform_search(self, query: str, max_results: int) -> Dict[str, Any]:
        """Perform the actual search using Tavily API."""
        if not self.api_key:
            return {
                'success': False,
                'error': 'Tavily API key not configured',
                'results': [],
                'query': query
            }
        
        try:
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.api_key}'
            }
            
            payload = {
                'query': query,
                'max_results': max_results,
                'include_domains': self._get_trusted_domains(),
                'exclude_domains': self._get_excluded_domains(),
                'search_depth': 'basic'
            }
            
            response = requests.post(
                f"{self.base_url}/search",
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return self._process_search_results(data, query)
            else:
                logger.error(f"Tavily API error: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'error': f'API error: {response.status_code}',
                    'results': [],
                    'query': query
                }
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error during web search: {e}")
            return {
                'success': False,
                'error': f'Request error: {str(e)}',
                'results': [],
                'query': query
            }
    
    def _process_search_results(self, data: Dict[str, Any], query: str) -> Dict[str, Any]:
        """Process and format search results."""
        try:
            results = data.get('results', [])
            processed_results = []
            
            for result in results:
                processed_result = {
                    'title': result.get('title', ''),
                    'url': result.get('url', ''),
                    'content': result.get('content', ''),
                    'published_date': result.get('published_date', ''),
                    'score': result.get('score', 0.0),
                    'relevance': self._calculate_relevance(result, query)
                }
                processed_results.append(processed_result)
            
            # Sort by relevance score
            processed_results.sort(key=lambda x: x['relevance'], reverse=True)
            
            return {
                'success': True,
                'results': processed_results,
                'query': query,
                'total_results': len(processed_results),
                'search_timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error processing search results: {e}")
            return {
                'success': False,
                'error': f'Processing error: {str(e)}',
                'results': [],
                'query': query
            }
    
    def _calculate_relevance(self, result: Dict[str, Any], query: str) -> float:
        """Calculate relevance score for a search result."""
        try:
            title = result.get('title', '').lower()
            content = result.get('content', '').lower()
            query_terms = query.lower().split()
            
            # Base score from Tavily
            base_score = result.get('score', 0.0)
            
            # Boost score for MS-related content
            ms_keywords = ['ms', 'multiple sclerosis', 'neurological', 'autoimmune', 'demyelination']
            ms_boost = 0.0
            for keyword in ms_keywords:
                if keyword in title or keyword in content:
                    ms_boost += 0.1
            
            # Boost score for medical/health domains
            url = result.get('url', '').lower()
            medical_domains = ['mayoclinic.org', 'webmd.com', 'healthline.com', 'ms-society', 'nationalmssociety.org']
            domain_boost = 0.0
            for domain in medical_domains:
                if domain in url:
                    domain_boost += 0.2
                    break
            
            # Calculate term frequency
            term_frequency = 0.0
            for term in query_terms:
                term_frequency += title.count(term) * 0.3
                term_frequency += content.count(term) * 0.1
            
            # Final relevance score
            relevance = base_score + ms_boost + domain_boost + term_frequency
            return min(relevance, 1.0)  # Cap at 1.0
            
        except Exception as e:
            logger.error(f"Error calculating relevance: {e}")
            return 0.0
    
    def _optimize_query_for_ms(self, query: str) -> str:
        """Optimize search query for MS-related content."""
        # Add MS context if not already present
        ms_indicators = ['ms', 'multiple sclerosis', 'neurological', 'autoimmune']
        if not any(indicator in query.lower() for indicator in ms_indicators):
            query = f"{query} multiple sclerosis MS"
        
        # Add medical context
        if 'treatment' in query.lower() or 'medication' in query.lower():
            query = f"{query} medical research clinical"
        
        if 'symptom' in query.lower() or 'fatigue' in query.lower():
            query = f"{query} neurological symptoms"
        
        return query
    
    def _get_trusted_domains(self) -> List[str]:
        """Get list of trusted domains for medical information."""
        return [
            'mayoclinic.org',
            'webmd.com',
            'healthline.com',
            'nationalmssociety.org',
            'ms-society.org.uk',
            'msif.org',
            'pubmed.ncbi.nlm.nih.gov',
            'clinicaltrials.gov',
            'fda.gov',
            'cdc.gov',
            'nih.gov'
        ]
    
    def _get_excluded_domains(self) -> List[str]:
        """Get list of domains to exclude from search results."""
        return [
            'wikipedia.org',  # Use knowledge base instead
            'reddit.com',
            'facebook.com',
            'twitter.com',
            'instagram.com',
            'youtube.com'
        ]
    
    def _get_cached_result(self, query: str) -> Optional[Dict[str, Any]]:
        """Get cached search result."""
        try:
            cache_key = f"web_search:{hash(query)}"
            return cache.get(cache_key)
        except Exception as e:
            logger.error(f"Error getting cached result: {e}")
            return None
    
    def _cache_result(self, query: str, result: Dict[str, Any]) -> None:
        """Cache search result."""
        try:
            cache_key = f"web_search:{hash(query)}"
            cache.set(cache_key, result, self.cache_timeout)
        except Exception as e:
            logger.error(f"Error caching result: {e}")
    
    def search_ms_research(self, topic: str, max_results: int = 5) -> Dict[str, Any]:
        """Search specifically for MS research and medical information."""
        research_query = f"multiple sclerosis {topic} research study clinical trial"
        return self.search(research_query, max_results, ms_specific=True)
    
    def search_treatment_info(self, treatment: str, max_results: int = 5) -> Dict[str, Any]:
        """Search for treatment information."""
        treatment_query = f"multiple sclerosis {treatment} treatment medication therapy"
        return self.search(treatment_query, max_results, ms_specific=True)
    
    def search_symptom_info(self, symptom: str, max_results: int = 5) -> Dict[str, Any]:
        """Search for symptom information."""
        symptom_query = f"multiple sclerosis {symptom} symptom management coping"
        return self.search(symptom_query, max_results, ms_specific=True)
    
    def search_latest_news(self, topic: str, max_results: int = 5) -> Dict[str, Any]:
        """Search for latest news and updates."""
        news_query = f"multiple sclerosis {topic} news 2024 2025 latest update"
        return self.search(news_query, max_results, ms_specific=True)
    
    def is_available(self) -> bool:
        """Check if web search service is available."""
        return bool(self.api_key)
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get information about the web search service."""
        return {
            'service_name': 'Tavily Web Search',
            'available': self.is_available(),
            'cache_timeout': self.cache_timeout,
            'max_results': self.max_results,
            'trusted_domains': len(self._get_trusted_domains()),
            'excluded_domains': len(self._get_excluded_domains())
        }


# Global instance
web_search_service = WebSearchService()
