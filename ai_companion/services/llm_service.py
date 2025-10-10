"""
LLM Service for AI Companion

Provides unified interface for GPT-4o-mini with caching, streaming,
and optimized performance for sub-10-second responses.
"""

import logging
import time
import hashlib
import json
from typing import Dict, List, Optional, Any, AsyncGenerator
from dataclasses import dataclass
from django.core.cache import cache

from django.conf import settings
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Structured response from LLM service."""
    content: str
    model_used: str
    tokens_used: int
    latency_ms: float
    confidence: Optional[float] = None
    sources: Optional[List[Dict]] = None


class LLMService:
    """
    Unified LLM service with GPT-4o-mini for fast, cost-effective responses.
    """
    
    def __init__(self):
        self.openai_client = None
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize LLM clients with proper configuration."""
        try:
            # Initialize OpenAI GPT-4o-mini (Primary)
            if settings.OPENAI_API_KEY:
                self.openai_client = ChatOpenAI(
                    model="gpt-4o-mini",
                    api_key=settings.OPENAI_API_KEY,
                    temperature=0.6,
                    max_tokens=512  # Reduced for faster responses
                )
                logger.info("OpenAI GPT-4o-mini client initialized successfully")
            else:
                logger.warning("OPENAI_API_KEY not found, OpenAI client not initialized")
                
        except Exception as e:
            logger.error(f"Error initializing LLM clients: {e}")
            raise
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        stream: bool = False,
        use_cache: bool = True,
        **kwargs
    ) -> LLMResponse:
        """
        Generate response using GPT-4o-mini with caching support.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            stream: Whether to stream the response
            use_cache: Whether to use cached responses for common queries
            **kwargs: Additional parameters for the LLM
            
        Returns:
            LLMResponse object with content and metadata
        """
        start_time = time.time()
        
        # Check cache first for common queries
        if use_cache and not stream:
            cache_key = self._generate_cache_key(messages)
            cached_response = cache.get(cache_key)
            if cached_response:
                logger.info(f"Cache hit for query: {cache_key[:20]}...")
                cached_response.latency_ms = (time.time() - start_time) * 1000
                return cached_response
        
        # Convert messages to LangChain format
        langchain_messages = self._convert_messages(messages)
        
        # Use GPT-4o-mini
        if self.openai_client:
            try:
                response = self._generate_with_openai(langchain_messages, stream, **kwargs)
                if response:
                    response.latency_ms = (time.time() - start_time) * 1000
                    
                    # Cache successful responses for common queries
                    if use_cache and not stream and response.confidence and response.confidence > 0.8:
                        cache_key = self._generate_cache_key(messages)
                        cache.set(cache_key, response, timeout=3600)  # Cache for 1 hour
                        logger.info(f"Cached response for query: {cache_key[:20]}...")
                    
                    return response
            except Exception as e:
                logger.error(f"OpenAI generation failed: {e}")
        
        # If generation fails, return error response
        return LLMResponse(
            content="I'm sorry, I'm experiencing technical difficulties. Please try again later.",
            model_used="error",
            tokens_used=0,
            latency_ms=(time.time() - start_time) * 1000,
            confidence=0.0
        )
    
    
    def _generate_with_openai(
        self,
        messages: List,
        stream: bool = False,
        **kwargs
    ) -> Optional[LLMResponse]:
        """Generate response using OpenAI GPT-4."""
        try:
            if stream:
                response = self.openai_client.stream(messages, **kwargs)
                content = ""
                for chunk in response:
                    if hasattr(chunk, 'content'):
                        content += chunk.content
                
                return LLMResponse(
                    content=content,
                    model_used="gpt-4o-mini",
                    tokens_used=self._estimate_tokens(content),
                    latency_ms=0,  # Will be set by caller
                    confidence=0.9
                )
            else:
                response = self.openai_client.invoke(messages, **kwargs)
                content = response.content if hasattr(response, 'content') else str(response)
                
                return LLMResponse(
                    content=content,
                    model_used="gpt-4o-mini",
                    tokens_used=self._estimate_tokens(content),
                    latency_ms=0,  # Will be set by caller
                    confidence=0.9
                )
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            return None
    
    def _convert_messages(self, messages: List[Dict[str, str]]) -> List:
        """Convert message dicts to LangChain message objects."""
        langchain_messages = []
        
        for msg in messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            
            if role == 'system':
                langchain_messages.append(SystemMessage(content=content))
            elif role == 'user':
                langchain_messages.append(HumanMessage(content=content))
            elif role == 'assistant':
                langchain_messages.append(AIMessage(content=content))
        
        return langchain_messages
    
    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count for text (rough approximation)."""
        # Simple estimation: ~4 characters per token
        return len(text) // 4
    
    def _generate_cache_key(self, messages: List[Dict[str, str]]) -> str:
        """Generate cache key for messages."""
        # Create a hash of the messages for caching
        message_str = json.dumps(messages, sort_keys=True)
        return f"llm_cache_{hashlib.md5(message_str.encode()).hexdigest()}"
    
    async def generate_response_async(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> LLMResponse:
        """Async version of generate_response."""
        # For now, we'll use the sync version
        # In production, you might want to implement proper async LLM calls
        return self.generate_response(messages, **kwargs)
    
    def get_available_models(self) -> List[str]:
        """Get list of available models."""
        models = []
        if self.openai_client:
            models.append("gpt-4o-mini")
        return models
    
    def is_healthy(self) -> bool:
        """Check if at least one LLM client is available."""
        return self.openai_client is not None


# Global instance
llm_service = LLMService()
