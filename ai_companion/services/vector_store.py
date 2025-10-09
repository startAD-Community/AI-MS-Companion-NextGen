"""
Vector Store Service for AI Companion

Provides ChromaDB integration for storing and retrieving MS knowledge
with similarity search and metadata filtering capabilities.
"""

import logging
import json
import uuid
from typing import List, Dict, Optional, Any, Tuple
from pathlib import Path

import chromadb
from chromadb.config import Settings
from django.conf import settings
from django.core.cache import cache

from .embedding_service import embedding_service

logger = logging.getLogger(__name__)


class VectorStoreService:
    """
    Service for managing vector storage and retrieval using ChromaDB.
    """
    
    def __init__(self, collection_name: str = "ms_knowledge"):
        """
        Initialize vector store service.
        
        Args:
            collection_name: Name of the ChromaDB collection
        """
        self.collection_name = collection_name
        self.client = None
        self.collection = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize ChromaDB client and collection."""
        try:
            # Determine persistence directory
            persist_directory = Path(settings.BASE_DIR) / "data" / "chroma_db"
            persist_directory.mkdir(parents=True, exist_ok=True)
            
            # Initialize ChromaDB client
            self.client = chromadb.PersistentClient(
                path=str(persist_directory),
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Get or create collection
            try:
                self.collection = self.client.get_collection(
                    name=self.collection_name,
                    embedding_function=None  # We'll handle embeddings ourselves
                )
                logger.info(f"Connected to existing collection: {self.collection_name}")
            except Exception:
                # Collection doesn't exist, create it
                self.collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "MS Companion Knowledge Base"}
                )
                logger.info(f"Created new collection: {self.collection_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}")
            raise
    
    def add_documents(
        self,
        documents: List[Dict[str, Any]],
        batch_size: int = 100
    ) -> bool:
        """
        Add documents to the vector store.
        
        Args:
            documents: List of document dicts with 'content', 'metadata', etc.
            batch_size: Number of documents to process at once
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Process documents in batches
            for i in range(0, len(documents), batch_size):
                batch = documents[i:i + batch_size]
                self._add_document_batch(batch)
                logger.info(f"Added batch {i//batch_size + 1} of documents")
            
            logger.info(f"Successfully added {len(documents)} documents to vector store")
            return True
            
        except Exception as e:
            logger.error(f"Error adding documents to vector store: {e}")
            return False
    
    def _add_document_batch(self, documents: List[Dict[str, Any]]):
        """Add a batch of documents to the collection."""
        # Extract content and metadata
        contents = []
        metadatas = []
        ids = []
        
        for doc in documents:
            # Generate unique ID if not provided
            doc_id = doc.get('id', str(uuid.uuid4()))
            ids.append(doc_id)
            
            # Extract content
            content = doc.get('content', '')
            contents.append(content)
            
            # Prepare metadata
            metadata = doc.get('metadata', {})
            metadata['document_id'] = doc_id
            metadata['content_length'] = len(content)
            metadatas.append(metadata)
        
        # Generate embeddings
        embeddings = embedding_service.generate_embeddings_batch(contents)
        
        # Add to collection
        self.collection.add(
            ids=ids,
            documents=contents,
            metadatas=metadatas,
            embeddings=embeddings
        )
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
        min_similarity: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents.
        
        Args:
            query: Search query
            top_k: Number of results to return
            filter_metadata: Metadata filters to apply
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of search results with content, metadata, and similarity scores
        """
        try:
            # Generate query embedding
            query_embedding = embedding_service.generate_embedding(query)
            
            # Prepare where clause for metadata filtering
            where_clause = None
            if filter_metadata:
                where_clause = self._build_where_clause(filter_metadata)
            
            # Search in collection
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_clause,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Process results
            search_results = []
            if results['documents'] and results['documents'][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0],
                    results['metadatas'][0],
                    results['distances'][0]
                )):
                    # Convert distance to similarity (ChromaDB uses cosine distance)
                    similarity = 1 - distance
                    
                    if similarity >= min_similarity:
                        search_results.append({
                            'content': doc,
                            'metadata': metadata,
                            'similarity': similarity,
                            'distance': distance,
                            'rank': i + 1
                        })
            
            logger.info(f"Found {len(search_results)} results for query: {query[:50]}...")
            return search_results
            
        except Exception as e:
            logger.error(f"Error searching vector store: {e}")
            return []
    
    def search_by_category(
        self,
        query: str,
        category: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search for documents in a specific category.
        
        Args:
            query: Search query
            category: Document category to filter by
            top_k: Number of results to return
            
        Returns:
            List of search results filtered by category
        """
        return self.search(
            query=query,
            top_k=top_k,
            filter_metadata={'category': category}
        )
    
    def get_document_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific document by ID.
        
        Args:
            doc_id: Document ID
            
        Returns:
            Document dict if found, None otherwise
        """
        try:
            results = self.collection.get(
                ids=[doc_id],
                include=['documents', 'metadatas']
            )
            
            if results['documents'] and results['documents'][0]:
                return {
                    'content': results['documents'][0][0],
                    'metadata': results['metadatas'][0][0]
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving document {doc_id}: {e}")
            return None
    
    def update_document(
        self,
        doc_id: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update an existing document.
        
        Args:
            doc_id: Document ID
            content: New content
            metadata: New metadata
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Generate new embedding
            embedding = embedding_service.generate_embedding(content)
            
            # Prepare metadata
            if metadata is None:
                metadata = {}
            metadata['content_length'] = len(content)
            
            # Update document
            self.collection.update(
                ids=[doc_id],
                documents=[content],
                metadatas=[metadata],
                embeddings=[embedding]
            )
            
            logger.info(f"Updated document: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating document {doc_id}: {e}")
            return False
    
    def delete_document(self, doc_id: str) -> bool:
        """
        Delete a document by ID.
        
        Args:
            doc_id: Document ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self.collection.delete(ids=[doc_id])
            logger.info(f"Deleted document: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document {doc_id}: {e}")
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the collection.
        
        Returns:
            Dict with collection statistics
        """
        try:
            count = self.collection.count()
            return {
                'total_documents': count,
                'collection_name': self.collection_name,
                'embedding_dimension': embedding_service.get_embedding_dimension()
            }
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {'error': str(e)}
    
    def clear_collection(self) -> bool:
        """
        Clear all documents from the collection.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Delete the collection and recreate it
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "MS Companion Knowledge Base"}
            )
            logger.info(f"Cleared collection: {self.collection_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error clearing collection: {e}")
            return False
    
    def _build_where_clause(self, filter_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Build ChromaDB where clause from metadata filters.
        
        Args:
            filter_metadata: Metadata filters
            
        Returns:
            ChromaDB where clause dict
        """
        where_clause = {}
        
        for key, value in filter_metadata.items():
            if isinstance(value, str):
                where_clause[key] = {"$eq": value}
            elif isinstance(value, list):
                where_clause[key] = {"$in": value}
            elif isinstance(value, dict):
                where_clause[key] = value
            else:
                where_clause[key] = {"$eq": value}
        
        return where_clause
    
    def search_similar_documents(
        self,
        reference_doc: str,
        top_k: int = 5,
        exclude_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find documents similar to a reference document.
        
        Args:
            reference_doc: Reference document content
            top_k: Number of similar documents to return
            exclude_id: Document ID to exclude from results
            
        Returns:
            List of similar documents
        """
        # Generate embedding for reference document
        ref_embedding = embedding_service.generate_embedding(reference_doc)
        
        # Search for similar documents
        results = self.collection.query(
            query_embeddings=[ref_embedding],
            n_results=top_k + (1 if exclude_id else 0),
            include=['documents', 'metadatas', 'distances', 'ids']
        )
        
        # Process and filter results
        similar_docs = []
        if results['documents'] and results['documents'][0]:
            for i, (doc, metadata, distance, doc_id) in enumerate(zip(
                results['documents'][0],
                results['metadatas'][0],
                results['distances'][0],
                results['ids'][0]
            )):
                # Skip excluded document
                if exclude_id and doc_id == exclude_id:
                    continue
                
                similarity = 1 - distance
                similar_docs.append({
                    'content': doc,
                    'metadata': metadata,
                    'similarity': similarity,
                    'document_id': doc_id
                })
                
                # Stop if we have enough results
                if len(similar_docs) >= top_k:
                    break
        
        return similar_docs


# Global instance
vector_store = VectorStoreService()
