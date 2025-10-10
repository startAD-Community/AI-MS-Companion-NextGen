"""
Embedding Service for AI Companion

Provides text embedding generation using sentence-transformers
with caching and batch processing capabilities.
"""

import logging
import hashlib
import pickle
from typing import List, Dict, Optional, Union
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from sentence_transformers import SentenceTransformer
import numpy as np

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Service for generating and caching text embeddings.
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize embedding service with specified model.
        
        Args:
            model_name: Name of the sentence transformer model to use
        """
        self.model_name = model_name
        self.model = None
        self.embedding_dim = 384  # Default for all-MiniLM-L6-v2
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the sentence transformer model."""
        try:
            self.model = SentenceTransformer(self.model_name)
            self.embedding_dim = self.model.get_sentence_embedding_dimension()
            logger.info(f"Embedding model '{self.model_name}' initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize embedding model: {e}")
            raise
    
    def generate_embedding(self, text: str, use_cache: bool = True) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text to embed
            use_cache: Whether to use cached embeddings
            
        Returns:
            List of float values representing the embedding
        """
        if not text or not text.strip():
            return [0.0] * self.embedding_dim
        
        # Check cache first
        if use_cache:
            cache_key = self._get_cache_key(text)
            cached_embedding = cache.get(cache_key)
            if cached_embedding is not None:
                logger.debug(f"Cache hit for embedding: {text[:50]}...")
                return cached_embedding
        
        # Generate embedding
        try:
            embedding = self.model.encode(text, convert_to_tensor=False)
            embedding_list = embedding.tolist()
            
            # Cache the result
            if use_cache:
                cache.set(cache_key, embedding_list, timeout=3600 * 24)  # 24 hours
            
            return embedding_list
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return [0.0] * self.embedding_dim
    
    def generate_embeddings_batch(
        self,
        texts: List[str],
        use_cache: bool = True,
        batch_size: int = 32
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of input texts to embed
            use_cache: Whether to use cached embeddings
            batch_size: Batch size for processing
            
        Returns:
            List of embeddings, one for each input text
        """
        if not texts:
            return []
        
        # Filter out empty texts
        valid_texts = [text for text in texts if text and text.strip()]
        if not valid_texts:
            return [[0.0] * self.embedding_dim] * len(texts)
        
        embeddings = []
        cache_keys = []
        uncached_indices = []
        uncached_texts = []
        
        # Check cache for each text
        if use_cache:
            for i, text in enumerate(valid_texts):
                cache_key = self._get_cache_key(text)
                cache_keys.append(cache_key)
                cached_embedding = cache.get(cache_key)
                if cached_embedding is not None:
                    embeddings.append(cached_embedding)
                else:
                    embeddings.append(None)
                    uncached_indices.append(i)
                    uncached_texts.append(text)
        else:
            uncached_texts = valid_texts
            uncached_indices = list(range(len(valid_texts)))
            embeddings = [None] * len(valid_texts)
        
        # Generate embeddings for uncached texts
        if uncached_texts:
            try:
                uncached_embeddings = self.model.encode(
                    uncached_texts,
                    convert_to_tensor=False,
                    batch_size=batch_size,
                    show_progress_bar=False
                )
                
                # Update embeddings list
                for i, embedding in enumerate(uncached_embeddings):
                    embedding_list = embedding.tolist()
                    embeddings[uncached_indices[i]] = embedding_list
                    
                    # Cache the result
                    if use_cache:
                        cache.set(cache_keys[uncached_indices[i]], embedding_list, timeout=3600 * 24)
                
                logger.info(f"Generated {len(uncached_texts)} new embeddings")
            except Exception as e:
                logger.error(f"Error generating batch embeddings: {e}")
                # Fill with zero embeddings for failed texts
                for i in uncached_indices:
                    embeddings[i] = [0.0] * self.embedding_dim
        
        # Handle empty texts in original list
        final_embeddings = []
        valid_idx = 0
        for text in texts:
            if text and text.strip():
                final_embeddings.append(embeddings[valid_idx])
                valid_idx += 1
            else:
                final_embeddings.append([0.0] * self.embedding_dim)
        
        return final_embeddings
    
    def similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding
            embedding2: Second embedding
            
        Returns:
            Cosine similarity score between -1 and 1
        """
        try:
            # Convert to numpy arrays
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
        except Exception as e:
            logger.error(f"Error calculating similarity: {e}")
            return 0.0
    
    def find_most_similar(
        self,
        query_embedding: List[float],
        candidate_embeddings: List[List[float]],
        top_k: int = 5
    ) -> List[Dict[str, Union[int, float]]]:
        """
        Find most similar embeddings to query.
        
        Args:
            query_embedding: Query embedding
            candidate_embeddings: List of candidate embeddings
            top_k: Number of top results to return
            
        Returns:
            List of dicts with 'index' and 'similarity' keys
        """
        similarities = []
        
        for i, candidate in enumerate(candidate_embeddings):
            similarity = self.similarity(query_embedding, candidate)
            similarities.append({
                'index': i,
                'similarity': similarity
            })
        
        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        
        return similarities[:top_k]
    
    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for text."""
        # Create hash of text + model name
        content = f"{self.model_name}:{text}"
        hash_obj = hashlib.md5(content.encode('utf-8'))
        return f"embedding:{hash_obj.hexdigest()}"
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings produced by this model."""
        return self.embedding_dim
    
    def clear_cache(self):
        """Clear all cached embeddings."""
        # This is a simple implementation - in production you might want
        # to use cache patterns to clear only embedding-related keys
        cache.clear()
        logger.info("Embedding cache cleared")
    
    def get_model_info(self) -> Dict[str, Union[str, int]]:
        """Get information about the current model."""
        return {
            'model_name': self.model_name,
            'embedding_dimension': self.embedding_dim,
            'cache_enabled': True
        }


# Global instance
embedding_service = EmbeddingService()
