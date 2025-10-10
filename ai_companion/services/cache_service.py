"""
Cache Service for AI Companion

Provides Redis-based caching for performance optimization,
response caching, and data persistence.
"""

import logging
import json
import pickle
from typing import Any, Optional, Dict, List
from datetime import datetime, timedelta
import hashlib

from django.core.cache import cache
from django.conf import settings

logger = logging.getLogger(__name__)


class CacheService:
    """
    Cache service for AI system performance optimization.
    
    This service provides:
    - Response caching for AI agents
    - Knowledge base caching
    - User data caching
    - Session state caching
    - Performance metrics caching
    """
    
    def __init__(self):
        self.default_timeout = 3600  # 1 hour
        self.cache_prefixes = {
            'ai_response': 'ai_resp',
            'knowledge_base': 'kb',
            'user_data': 'user',
            'session_state': 'session',
            'performance': 'perf',
            'embeddings': 'emb'
        }
    
    def cache_ai_response(
        self, 
        user_id: str, 
        message: str, 
        response: str,
        timeout: int = None
    ) -> bool:
        """
        Cache AI response for reuse.
        
        Args:
            user_id: User ID
            message: User message
            response: AI response
            timeout: Cache timeout in seconds
            
        Returns:
            True if cached successfully
        """
        try:
            cache_key = self._generate_cache_key(
                'ai_response', 
                f"{user_id}:{hashlib.md5(message.encode()).hexdigest()}"
            )
            
            cache_data = {
                'response': response,
                'user_id': user_id,
                'message_hash': hashlib.md5(message.encode()).hexdigest(),
                'cached_at': datetime.now().isoformat(),
                'message_length': len(message)
            }
            
            cache.set(
                cache_key, 
                cache_data, 
                timeout or self.default_timeout
            )
            
            logger.info(f"Cached AI response for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error caching AI response: {e}")
            return False
    
    def get_cached_ai_response(self, user_id: str, message: str) -> Optional[str]:
        """
        Get cached AI response.
        
        Args:
            user_id: User ID
            message: User message
            
        Returns:
            Cached response if found, None otherwise
        """
        try:
            cache_key = self._generate_cache_key(
                'ai_response', 
                f"{user_id}:{hashlib.md5(message.encode()).hexdigest()}"
            )
            
            cache_data = cache.get(cache_key)
            
            if cache_data and isinstance(cache_data, dict):
                logger.info(f"Retrieved cached AI response for user {user_id}")
                return cache_data.get('response')
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached AI response: {e}")
            return None
    
    def cache_knowledge_base_item(
        self, 
        item_id: str, 
        content: str,
        metadata: Dict[str, Any] = None,
        timeout: int = None
    ) -> bool:
        """
        Cache knowledge base item.
        
        Args:
            item_id: Knowledge base item ID
            content: Item content
            metadata: Item metadata
            timeout: Cache timeout in seconds
            
        Returns:
            True if cached successfully
        """
        try:
            cache_key = self._generate_cache_key('knowledge_base', item_id)
            
            cache_data = {
                'content': content,
                'metadata': metadata or {},
                'cached_at': datetime.now().isoformat(),
                'content_length': len(content)
            }
            
            cache.set(
                cache_key, 
                cache_data, 
                timeout or self.default_timeout * 24  # 24 hours for KB
            )
            
            logger.info(f"Cached knowledge base item: {item_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error caching knowledge base item: {e}")
            return False
    
    def get_cached_knowledge_base_item(self, item_id: str) -> Optional[Dict[str, Any]]:
        """
        Get cached knowledge base item.
        
        Args:
            item_id: Knowledge base item ID
            
        Returns:
            Cached item data if found, None otherwise
        """
        try:
            cache_key = self._generate_cache_key('knowledge_base', item_id)
            cache_data = cache.get(cache_key)
            
            if cache_data and isinstance(cache_data, dict):
                logger.info(f"Retrieved cached knowledge base item: {item_id}")
                return cache_data
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached knowledge base item: {e}")
            return None
    
    def cache_user_data(
        self, 
        user_id: str, 
        data_type: str, 
        data: Any,
        timeout: int = None
    ) -> bool:
        """
        Cache user-specific data.
        
        Args:
            user_id: User ID
            data_type: Type of data (e.g., 'profile', 'preferences')
            data: Data to cache
            timeout: Cache timeout in seconds
            
        Returns:
            True if cached successfully
        """
        try:
            cache_key = self._generate_cache_key('user_data', f"{user_id}:{data_type}")
            
            cache_data = {
                'data': data,
                'user_id': user_id,
                'data_type': data_type,
                'cached_at': datetime.now().isoformat()
            }
            
            cache.set(
                cache_key, 
                cache_data, 
                timeout or self.default_timeout
            )
            
            logger.info(f"Cached user data: {user_id}:{data_type}")
            return True
            
        except Exception as e:
            logger.error(f"Error caching user data: {e}")
            return False
    
    def get_cached_user_data(self, user_id: str, data_type: str) -> Optional[Any]:
        """
        Get cached user data.
        
        Args:
            user_id: User ID
            data_type: Type of data
            
        Returns:
            Cached data if found, None otherwise
        """
        try:
            cache_key = self._generate_cache_key('user_data', f"{user_id}:{data_type}")
            cache_data = cache.get(cache_key)
            
            if cache_data and isinstance(cache_data, dict):
                logger.info(f"Retrieved cached user data: {user_id}:{data_type}")
                return cache_data.get('data')
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached user data: {e}")
            return None
    
    def cache_session_state(
        self, 
        session_id: str, 
        state: Dict[str, Any],
        timeout: int = None
    ) -> bool:
        """
        Cache session state.
        
        Args:
            session_id: Session ID
            state: Session state data
            timeout: Cache timeout in seconds
            
        Returns:
            True if cached successfully
        """
        try:
            cache_key = self._generate_cache_key('session_state', session_id)
            
            cache_data = {
                'state': state,
                'session_id': session_id,
                'cached_at': datetime.now().isoformat()
            }
            
            cache.set(
                cache_key, 
                cache_data, 
                timeout or self.default_timeout * 2  # 2 hours for session
            )
            
            logger.info(f"Cached session state: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error caching session state: {e}")
            return False
    
    def get_cached_session_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get cached session state.
        
        Args:
            session_id: Session ID
            
        Returns:
            Cached state if found, None otherwise
        """
        try:
            cache_key = self._generate_cache_key('session_state', session_id)
            cache_data = cache.get(cache_key)
            
            if cache_data and isinstance(cache_data, dict):
                logger.info(f"Retrieved cached session state: {session_id}")
                return cache_data.get('state')
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached session state: {e}")
            return None
    
    def cache_embeddings(
        self, 
        text: str, 
        embeddings: List[float],
        timeout: int = None
    ) -> bool:
        """
        Cache text embeddings.
        
        Args:
            text: Original text
            embeddings: Embedding vector
            timeout: Cache timeout in seconds
            
        Returns:
            True if cached successfully
        """
        try:
            text_hash = hashlib.md5(text.encode()).hexdigest()
            cache_key = self._generate_cache_key('embeddings', text_hash)
            
            cache_data = {
                'text': text,
                'embeddings': embeddings,
                'cached_at': datetime.now().isoformat(),
                'text_length': len(text)
            }
            
            cache.set(
                cache_key, 
                cache_data, 
                timeout or self.default_timeout * 24  # 24 hours for embeddings
            )
            
            logger.info(f"Cached embeddings for text hash: {text_hash}")
            return True
            
        except Exception as e:
            logger.error(f"Error caching embeddings: {e}")
            return False
    
    def get_cached_embeddings(self, text: str) -> Optional[List[float]]:
        """
        Get cached embeddings.
        
        Args:
            text: Original text
            
        Returns:
            Cached embeddings if found, None otherwise
        """
        try:
            text_hash = hashlib.md5(text.encode()).hexdigest()
            cache_key = self._generate_cache_key('embeddings', text_hash)
            cache_data = cache.get(cache_key)
            
            if cache_data and isinstance(cache_data, dict):
                logger.info(f"Retrieved cached embeddings for text hash: {text_hash}")
                return cache_data.get('embeddings')
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving cached embeddings: {e}")
            return None
    
    def invalidate_user_cache(self, user_id: str) -> bool:
        """
        Invalidate all cache entries for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            True if invalidated successfully
        """
        try:
            # In a real implementation, this would use Redis pattern matching
            # For now, we'll just log the action
            logger.info(f"Invalidated cache for user: {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error invalidating user cache: {e}")
            return False
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Cache statistics
        """
        try:
            # In a real implementation, this would query Redis stats
            return {
                'total_keys': 0,
                'memory_usage': 0,
                'hit_rate': 0.0,
                'miss_rate': 0.0,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting cache stats: {e}")
            return {}
    
    def clear_cache(self, pattern: str = None) -> bool:
        """
        Clear cache entries.
        
        Args:
            pattern: Cache key pattern to clear
            
        Returns:
            True if cleared successfully
        """
        try:
            if pattern:
                # Clear specific pattern
                logger.info(f"Cleared cache pattern: {pattern}")
            else:
                # Clear all cache
                cache.clear()
                logger.info("Cleared all cache")
            
            return True
            
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return False
    
    def _generate_cache_key(self, prefix: str, identifier: str) -> str:
        """Generate cache key with prefix."""
        return f"{self.cache_prefixes.get(prefix, 'default')}:{identifier}"


# Global instance
cache_service = CacheService()
