"""
LLM Service for AI Companion

Provides unified interface for Gemini (primary) and GPT-4 (fallback)
with automatic fallback, token counting, and response streaming.
"""

import logging
import time
from typing import Dict, List, Optional, Any, AsyncGenerator
from dataclasses import dataclass

from django.conf import settings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.outputs import LLMResult, Generation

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
    Unified LLM service with Gemini primary and GPT-4 fallback.
    """
    
    def __init__(self):
        self.gemini_client = None
        self.openai_client = None
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize LLM clients with proper configuration."""
        try:
            # Initialize Gemini (Primary)
            if settings.GEMINI_API_KEY:
                self.gemini_client = ChatGoogleGenerativeAI(
                    model="gemini-2.5-flash",
                    google_api_key=settings.GEMINI_API_KEY,
                    convert_system_message_to_human=True
                )
                logger.info("Gemini client initialized successfully")
            else:
                logger.warning("GEMINI_API_KEY not found, Gemini client not initialized")
            
            # Initialize OpenAI (Fallback)
            if settings.OPENAI_API_KEY:
                self.openai_client = ChatOpenAI(
                    model="gpt-4",
                    api_key=settings.OPENAI_API_KEY,
                    temperature=0.7,
                    max_tokens=2048
                )
                logger.info("OpenAI client initialized successfully")
            else:
                logger.warning("OPENAI_API_KEY not found, OpenAI client not initialized")
                
        except Exception as e:
            logger.error(f"Error initializing LLM clients: {e}")
            raise
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        stream: bool = False,
        **kwargs
    ) -> LLMResponse:
        """
        Generate response using primary model with automatic fallback.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            stream: Whether to stream the response
            **kwargs: Additional parameters for the LLM
            
        Returns:
            LLMResponse object with content and metadata
        """
        start_time = time.time()
        
        # Convert messages to LangChain format
        langchain_messages = self._convert_messages(messages)
        
        # Try Gemini first (primary)
        if self.gemini_client:
            try:
                response = self._generate_with_gemini(langchain_messages, stream, **kwargs)
                if response:
                    response.latency_ms = (time.time() - start_time) * 1000
                    return response
            except Exception as e:
                logger.warning(f"Gemini generation failed: {e}, falling back to GPT-4")
        
        # Fallback to GPT-4
        if self.openai_client:
            try:
                response = self._generate_with_openai(langchain_messages, stream, **kwargs)
                if response:
                    response.latency_ms = (time.time() - start_time) * 1000
                    return response
            except Exception as e:
                logger.error(f"OpenAI generation also failed: {e}")
        
        # If both fail, return error response
        return LLMResponse(
            content="I'm sorry, I'm experiencing technical difficulties. Please try again later.",
            model_used="error",
            tokens_used=0,
            latency_ms=(time.time() - start_time) * 1000,
            confidence=0.0
        )
    
    def _generate_with_gemini(
        self,
        messages: List,
        stream: bool = False,
        **kwargs
    ) -> Optional[LLMResponse]:
        """Generate response using Gemini."""
        try:
            # Filter out unsupported parameters for Gemini
            gemini_kwargs = {k: v for k, v in kwargs.items() 
                           if k not in ['temperature', 'max_tokens', 'max_output_tokens']}
            
            if stream:
                # For streaming, we'll handle it differently
                response = self.gemini_client.stream(messages, **gemini_kwargs)
                content = ""
                for chunk in response:
                    if hasattr(chunk, 'content'):
                        content += chunk.content
                
                return LLMResponse(
                    content=content,
                    model_used="gemini-2.5-flash",
                    tokens_used=self._estimate_tokens(content),
                    latency_ms=0,  # Will be set by caller
                    confidence=0.9
                )
            else:
                response = self.gemini_client.invoke(messages, **gemini_kwargs)
                content = response.content if hasattr(response, 'content') else str(response)
                
                return LLMResponse(
                    content=content,
                    model_used="gemini-2.5-flash",
                    tokens_used=self._estimate_tokens(content),
                    latency_ms=0,  # Will be set by caller
                    confidence=0.9
                )
        except Exception as e:
            logger.error(f"Gemini generation error: {e}")
            return None
    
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
                    model_used="gpt-4",
                    tokens_used=self._estimate_tokens(content),
                    latency_ms=0,  # Will be set by caller
                    confidence=0.85
                )
            else:
                response = self.openai_client.invoke(messages, **kwargs)
                content = response.content if hasattr(response, 'content') else str(response)
                
                return LLMResponse(
                    content=content,
                    model_used="gpt-4",
                    tokens_used=self._estimate_tokens(content),
                    latency_ms=0,  # Will be set by caller
                    confidence=0.85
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
        if self.gemini_client:
            models.append("gemini-1.5-pro")
        if self.openai_client:
            models.append("gpt-4")
        return models
    
    def is_healthy(self) -> bool:
        """Check if at least one LLM client is available."""
        return self.gemini_client is not None or self.openai_client is not None


# Global instance
llm_service = LLMService()
