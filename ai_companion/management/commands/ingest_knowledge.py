"""
Django management command to ingest MS knowledge base into vector store.

Usage:
    python manage.py ingest_knowledge
    python manage.py ingest_knowledge --clear
    python manage.py ingest_knowledge --file ms_information.json
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from ai_companion.services.vector_store import vector_store

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Ingest MS knowledge base into vector store for AI Companion'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing knowledge base before ingesting',
        )
        parser.add_argument(
            '--file',
            type=str,
            help='Ingest specific knowledge base file only',
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=50,
            help='Batch size for processing documents (default: 50)',
        )
    
    def handle(self, *args, **options):
        """Main command handler."""
        try:
            # Clear collection if requested
            if options['clear']:
                self.stdout.write('Clearing existing knowledge base...')
                if vector_store.clear_collection():
                    self.stdout.write(
                        self.style.SUCCESS('Successfully cleared knowledge base')
                    )
                else:
                    raise CommandError('Failed to clear knowledge base')
            
            # Get knowledge base files to process
            knowledge_files = self._get_knowledge_files(options.get('file'))
            
            if not knowledge_files:
                raise CommandError('No knowledge base files found')
            
            # Process each file
            total_documents = 0
            for file_path in knowledge_files:
                documents = self._load_knowledge_file(file_path)
                if documents:
                    success = self._ingest_documents(
                        documents, 
                        options['batch_size']
                    )
                    if success:
                        total_documents += len(documents)
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'Successfully ingested {len(documents)} documents from {file_path.name}'
                            )
                        )
                    else:
                        raise CommandError(f'Failed to ingest documents from {file_path.name}')
            
            # Display final statistics
            stats = vector_store.get_collection_stats()
            self.stdout.write(
                self.style.SUCCESS(
                    f'Knowledge base ingestion complete! '
                    f'Total documents: {stats.get("total_documents", 0)}'
                )
            )
            
        except Exception as e:
            logger.error(f'Error during knowledge base ingestion: {e}')
            raise CommandError(f'Knowledge base ingestion failed: {e}')
    
    def _get_knowledge_files(self, specific_file: str = None) -> List[Path]:
        """Get list of knowledge base files to process."""
        knowledge_base_dir = Path(settings.BASE_DIR) / 'ai_companion' / 'knowledge_base'
        
        if not knowledge_base_dir.exists():
            raise CommandError(f'Knowledge base directory not found: {knowledge_base_dir}')
        
        if specific_file:
            # Process specific file
            file_path = knowledge_base_dir / specific_file
            if file_path.exists() and file_path.suffix == '.json':
                return [file_path]
            else:
                raise CommandError(f'Knowledge base file not found: {file_path}')
        else:
            # Process all JSON files
            json_files = list(knowledge_base_dir.glob('*.json'))
            if not json_files:
                raise CommandError('No JSON files found in knowledge base directory')
            return json_files
    
    def _load_knowledge_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """Load and validate knowledge base file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if not isinstance(data, list):
                raise ValueError('Knowledge base file must contain a JSON array')
            
            # Validate document structure
            validated_documents = []
            for i, doc in enumerate(data):
                if not isinstance(doc, dict):
                    self.stdout.write(
                        self.style.WARNING(
                            f'Skipping invalid document at index {i} in {file_path.name}'
                        )
                    )
                    continue
                
                # Ensure required fields
                if 'content' not in doc:
                    self.stdout.write(
                        self.style.WARNING(
                            f'Skipping document without content at index {i} in {file_path.name}'
                        )
                    )
                    continue
                
                # Set default values for optional fields
                doc.setdefault('id', f'{file_path.stem}_{i:03d}')
                doc.setdefault('title', doc.get('content', '')[:100] + '...')
                doc.setdefault('category', file_path.stem)
                doc.setdefault('tags', [])
                doc.setdefault('source', 'MS Companion Knowledge Base')
                doc.setdefault('last_updated', '2024-01-01')
                
                # Add metadata for vector store
                doc['metadata'] = {
                    'title': doc['title'],
                    'category': doc['category'],
                    'tags': ', '.join(doc['tags']) if doc['tags'] else '',  # Convert list to string
                    'source': doc['source'],
                    'last_updated': doc['last_updated'],
                    'file_source': file_path.name
                }
                
                validated_documents.append(doc)
            
            self.stdout.write(f'Loaded {len(validated_documents)} documents from {file_path.name}')
            return validated_documents
            
        except json.JSONDecodeError as e:
            raise CommandError(f'Invalid JSON in {file_path.name}: {e}')
        except Exception as e:
            raise CommandError(f'Error loading {file_path.name}: {e}')
    
    def _ingest_documents(
        self, 
        documents: List[Dict[str, Any]], 
        batch_size: int
    ) -> bool:
        """Ingest documents into vector store."""
        try:
            return vector_store.add_documents(documents, batch_size=batch_size)
        except Exception as e:
            logger.error(f'Error ingesting documents: {e}')
            return False
