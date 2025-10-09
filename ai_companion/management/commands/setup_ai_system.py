"""
Django management command to set up the AI system.

This command initializes the AI system components including:
- Vector store setup
- Knowledge base ingestion
- Agent initialization
- System health checks
"""

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Set up the AI Companion system'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-ingestion',
            action='store_true',
            help='Skip knowledge base ingestion',
        )
        parser.add_argument(
            '--clear-existing',
            action='store_true',
            help='Clear existing knowledge base before ingestion',
        )
        parser.add_argument(
            '--test-agents',
            action='store_true',
            help='Run agent tests after setup',
        )
    
    def handle(self, *args, **options):
        """Main command handler."""
        try:
            self.stdout.write('Setting up AI Companion system...')
            
            # Check environment variables
            self._check_environment()
            
            # Initialize vector store
            self._setup_vector_store()
            
            # Ingest knowledge base
            if not options['skip_ingestion']:
                self._ingest_knowledge_base(options['clear_existing'])
            
            # Test agents
            if options['test_agents']:
                self._test_agents()
            
            # Run health checks
            self._run_health_checks()
            
            self.stdout.write(
                self.style.SUCCESS('AI Companion system setup completed successfully!')
            )
            
        except Exception as e:
            logger.error(f'Error setting up AI system: {e}')
            raise CommandError(f'AI system setup failed: {e}')
    
    def _check_environment(self):
        """Check required environment variables."""
        self.stdout.write('Checking environment variables...')
        
        required_vars = [
            'GEMINI_API_KEY',
            'OPENAI_API_KEY',
            'LANGCHAIN_API_KEY'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not getattr(settings, var, None):
                missing_vars.append(var)
        
        if missing_vars:
            self.stdout.write(
                self.style.WARNING(
                    f'Missing environment variables: {", ".join(missing_vars)}'
                )
            )
            self.stdout.write(
                'Please add these to your .env file or environment configuration.'
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('All required environment variables found')
            )
    
    def _setup_vector_store(self):
        """Set up vector store."""
        self.stdout.write('Setting up vector store...')
        
        try:
            from ai_companion.services.vector_store import vector_store
            
            # Test vector store connection
            stats = vector_store.get_collection_stats()
            self.stdout.write(
                self.style.SUCCESS(f'Vector store connected. Documents: {stats.get("total_documents", 0)}')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Vector store setup failed: {e}')
            )
            raise
    
    def _ingest_knowledge_base(self, clear_existing=False):
        """Ingest knowledge base."""
        self.stdout.write('Ingesting knowledge base...')
        
        try:
            from django.core.management import call_command
            
            if clear_existing:
                self.stdout.write('Clearing existing knowledge base...')
                call_command('ingest_knowledge', '--clear')
            else:
                call_command('ingest_knowledge')
            
            self.stdout.write(
                self.style.SUCCESS('Knowledge base ingestion completed')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Knowledge base ingestion failed: {e}')
            )
            raise
    
    def _test_agents(self):
        """Test agent functionality."""
        self.stdout.write('Testing agents...')
        
        try:
            from ai_companion.agents.safety_agent import SafetyAgent
            from ai_companion.agents.conversation_agent import ConversationAgent
            from ai_companion.agents.knowledge_agent import KnowledgeAgent
            
            # Test safety agent
            safety_agent = SafetyAgent()
            safety_info = safety_agent.get_agent_info()
            self.stdout.write(f'Safety agent: {safety_info["name"]}')
            
            # Test conversation agent
            conversation_agent = ConversationAgent()
            conversation_info = conversation_agent.get_agent_info()
            self.stdout.write(f'Conversation agent: {conversation_info["name"]}')
            
            # Test knowledge agent
            knowledge_agent = KnowledgeAgent()
            knowledge_info = knowledge_agent.get_agent_info()
            self.stdout.write(f'Knowledge agent: {knowledge_info["name"]}')
            
            self.stdout.write(
                self.style.SUCCESS('Agent tests completed')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Agent tests failed: {e}')
            )
            raise
    
    def _run_health_checks(self):
        """Run system health checks."""
        self.stdout.write('Running health checks...')
        
        try:
            from ai_companion.services.llm_service import llm_service
            from ai_companion.services.vector_store import vector_store
            from ai_companion.graphs.chat_graph import chat_graph
            
            # Check LLM service
            if llm_service.is_healthy():
                self.stdout.write('✓ LLM service healthy')
            else:
                self.stdout.write('✗ LLM service unhealthy')
            
            # Check vector store
            stats = vector_store.get_collection_stats()
            if stats.get('total_documents', 0) > 0:
                self.stdout.write('✓ Vector store healthy')
            else:
                self.stdout.write('✗ Vector store empty or unhealthy')
            
            # Check chat graph
            agent_info = chat_graph.get_agent_info()
            if len(agent_info) > 0:
                self.stdout.write('✓ Chat graph healthy')
            else:
                self.stdout.write('✗ Chat graph unhealthy')
            
            self.stdout.write(
                self.style.SUCCESS('Health checks completed')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Health checks failed: {e}')
            )
            raise
