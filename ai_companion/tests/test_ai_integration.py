"""
Unit tests for AI integration components.

Tests agents, graph routing, reference parser, and other AI components.
"""

import unittest
from unittest.mock import patch, MagicMock, Mock
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
import json

from ai_companion.models import ChatSession, ChatMessage, AIAgentLog
from ai_companion.services.reference_parser import reference_parser
from ai_companion.services.safety_service import safety_service
from ai_companion.services.consent_service import consent_service
from ai_companion.services.monitoring_service import monitoring_service
from ai_companion.agents.base_agent import BaseAgent, AgentResponse
from ai_companion.agents.safety_agent import SafetyAgent
from ai_companion.agents.conversation_agent import ConversationAgent
from ai_companion.agents.knowledge_agent import KnowledgeAgent
from ai_companion.graphs.chat_graph import ChatGraph

User = get_user_model()


class TestReferenceParser(TestCase):
    """Test reference parser functionality."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='password123',
            role='patient'
        )
    
    def test_parse_message_no_mentions(self):
        """Test parsing message with no @-mentions."""
        message = "Hello, how are you today?"
        result = reference_parser.parse_message(message, self.user)
        
        self.assertEqual(result['cleaned_message'], message)
        self.assertEqual(result['referenced_data'], {})
    
    def test_parse_message_with_mentions(self):
        """Test parsing message with @-mentions."""
        message = "Tell me about @journal:recent and @symptoms:all"
        result = reference_parser.parse_message(message, self.user)
        
        self.assertIn('journal', result['referenced_data'])
        self.assertIn('symptoms', result['referenced_data'])
        self.assertNotIn('@journal:recent', result['cleaned_message'])
        self.assertNotIn('@symptoms:all', result['cleaned_message'])
    
    def test_parse_message_invalid_mention(self):
        """Test parsing message with invalid @-mention."""
        message = "Tell me about @invalid:123"
        result = reference_parser.parse_message(message, self.user)
        
        self.assertEqual(result['cleaned_message'], message)
        self.assertEqual(result['referenced_data'], {})


class TestSafetyService(TestCase):
    """Test safety service functionality."""
    
    def setUp(self):
        self.safety_service = safety_service
    
    def test_crisis_detection(self):
        """Test crisis detection functionality."""
        crisis_message = "I want to kill myself"
        result = self.safety_service.analyze_safety(crisis_message)
        
        self.assertTrue(result['crisis_detected'])
        self.assertEqual(result['risk_level'], 'critical')
        self.assertTrue(result['requires_escalation'])
    
    def test_severe_distress_detection(self):
        """Test severe distress detection."""
        distress_message = "I feel hopeless and can't go on"
        result = self.safety_service.analyze_safety(distress_message)
        
        self.assertTrue(result['severe_distress'])
        self.assertEqual(result['risk_level'], 'high')
        self.assertTrue(result['requires_escalation'])
    
    def test_medical_emergency_detection(self):
        """Test medical emergency detection."""
        emergency_message = "I have severe chest pain and can't breathe"
        result = self.safety_service.analyze_safety(emergency_message)
        
        self.assertTrue(result['medical_emergency'])
        self.assertEqual(result['risk_level'], 'critical')
        self.assertTrue(result['requires_escalation'])
    
    def test_safe_message(self):
        """Test safe message analysis."""
        safe_message = "How are you doing today?"
        result = self.safety_service.analyze_safety(safe_message)
        
        self.assertTrue(result['is_safe'])
        self.assertEqual(result['risk_level'], 'low')
        self.assertFalse(result['requires_escalation'])
    
    def test_emergency_resources(self):
        """Test emergency resource provision."""
        crisis_message = "I want to end my life"
        result = self.safety_service.analyze_safety(crisis_message)
        
        self.assertIn('emergency_resources', result)
        self.assertGreater(len(result['emergency_resources']), 0)


class TestConsentService(TestCase):
    """Test consent service functionality."""
    
    def setUp(self):
        self.consent_service = consent_service
        self.user_id = "test_user_123"
    
    def test_consent_validation(self):
        """Test consent validation."""
        result = self.consent_service.validate_consent(
            self.user_id, 
            'journal_access', 
            'ai_analysis'
        )
        
        self.assertIn('consent_given', result)
        self.assertIn('consent_type', result)
        self.assertIn('message', result)
    
    def test_get_consent_preferences(self):
        """Test getting consent preferences."""
        preferences = self.consent_service.get_user_consent_preferences(self.user_id)
        
        self.assertIsInstance(preferences, dict)
        self.assertIn('last_updated', preferences)
    
    def test_update_consent_preferences(self):
        """Test updating consent preferences."""
        new_preferences = {
            'journal_access': True,
            'ai_analysis': False
        }
        
        result = self.consent_service.update_consent_preferences(
            self.user_id, 
            new_preferences
        )
        
        self.assertTrue(result)
    
    def test_consent_summary(self):
        """Test getting consent summary."""
        summary = self.consent_service.get_consent_summary(self.user_id)
        
        self.assertIn('user_id', summary)
        self.assertIn('consent_status', summary)
        self.assertIn('data_access', summary)
        self.assertIn('compliance_status', summary)


class TestMonitoringService(TestCase):
    """Test monitoring service functionality."""
    
    def setUp(self):
        self.monitoring_service = monitoring_service
    
    def test_start_agent_monitoring(self):
        """Test starting agent monitoring."""
        session_id = self.monitoring_service.start_agent_monitoring(
            'test_agent', 
            'user_123', 
            'session_456'
        )
        
        self.assertIsNotNone(session_id)
        self.assertIn('test_agent', session_id)
    
    def test_end_agent_monitoring(self):
        """Test ending agent monitoring."""
        session_id = self.monitoring_service.start_agent_monitoring(
            'test_agent', 
            'user_123', 
            'session_456'
        )
        
        result = self.monitoring_service.end_agent_monitoring(
            session_id, 
            success=True
        )
        
        self.assertIn('execution_time_ms', result)
        self.assertTrue(result['success'])
    
    def test_performance_metrics(self):
        """Test getting performance metrics."""
        metrics = self.monitoring_service.get_performance_metrics()
        
        self.assertIn('total_requests', metrics)
        self.assertIn('success_rate', metrics)
        self.assertIn('error_rate', metrics)
        self.assertIn('average_response_time_ms', metrics)
    
    def test_system_health_check(self):
        """Test system health check."""
        health = self.monitoring_service.check_system_health()
        
        self.assertIn('status', health)
        self.assertIn('issues', health)
        self.assertIn('metrics', health)
    
    def test_user_satisfaction_tracking(self):
        """Test user satisfaction tracking."""
        result = self.monitoring_service.track_user_satisfaction(
            'user_123', 
            'session_456', 
            rating=5,
            feedback="Great response!"
        )
        
        self.assertTrue(result)


class TestBaseAgent(TestCase):
    """Test base agent functionality."""
    
    def setUp(self):
        self.agent = BaseAgent(
            agent_name="test_agent",
            system_prompt="You are a test agent."
        )
    
    def test_agent_initialization(self):
        """Test agent initialization."""
        self.assertEqual(self.agent.agent_name, "test_agent")
        self.assertIn("test agent", self.agent.system_prompt.lower())
    
    def test_create_agent_response(self):
        """Test creating agent response."""
        response = self.agent.create_agent_response(
            content="Test response",
            confidence=0.9,
            metadata={"test": "data"}
        )
        
        self.assertIsInstance(response, AgentResponse)
        self.assertEqual(response.content, "Test response")
        self.assertEqual(response.confidence, 0.9)
        self.assertEqual(response.metadata["test"], "data")
    
    def test_handle_error(self):
        """Test error handling."""
        error = Exception("Test error")
        response = self.agent.handle_error(error, "Test error message")
        
        self.assertIsInstance(response, AgentResponse)
        self.assertIn("error", response.content.lower())
        self.assertEqual(response.confidence, 0.0)


class TestSafetyAgent(TestCase):
    """Test safety agent functionality."""
    
    def setUp(self):
        self.agent = SafetyAgent()
    
    def test_agent_initialization(self):
        """Test safety agent initialization."""
        self.assertEqual(self.agent.agent_name, "safety")
        self.assertIn("safety", self.agent.system_prompt.lower())
    
    @patch('ai_companion.agents.safety_agent.LLMService')
    def test_process_safe_message(self, mock_llm_service):
        """Test processing safe message."""
        # Mock LLM service
        mock_llm = Mock()
        mock_llm.invoke.return_value.content = "Safe message"
        mock_llm_service.return_value.get_primary_llm.return_value = mock_llm
        
        state = {
            'user_message': 'Hello, how are you?',
            'conversation_history': []
        }
        
        response = self.agent.process(state)
        
        self.assertIsInstance(response, AgentResponse)
        self.assertTrue(response.confidence > 0)
    
    @patch('ai_companion.agents.safety_agent.LLMService')
    def test_process_crisis_message(self, mock_llm_service):
        """Test processing crisis message."""
        # Mock LLM service
        mock_llm = Mock()
        mock_llm.invoke.return_value.content = "Crisis detected"
        mock_llm_service.return_value.get_primary_llm.return_value = mock_llm
        
        state = {
            'user_message': 'I want to kill myself',
            'conversation_history': []
        }
        
        response = self.agent.process(state)
        
        self.assertIsInstance(response, AgentResponse)
        self.assertTrue(response.metadata.get('crisis_detected', False))


class TestChatGraph(TestCase):
    """Test chat graph functionality."""
    
    def setUp(self):
        self.chat_graph = ChatGraph()
        self.user_id = "test_user_123"
        self.session_id = "test_session_456"
    
    def test_chat_graph_initialization(self):
        """Test chat graph initialization."""
        self.assertIsNotNone(self.chat_graph.agents)
        self.assertIn('safety', self.chat_graph.agents)
        self.assertIn('conversation', self.chat_graph.agents)
        self.assertIn('knowledge', self.chat_graph.agents)
    
    @patch('ai_companion.graphs.chat_graph.reference_parser')
    def test_process_message(self, mock_parser):
        """Test processing user message."""
        # Mock reference parser
        mock_parser.parse_message.return_value = {
            'referenced_data': {},
            'cleaned_message': 'Hello'
        }
        
        # Mock graph invoke
        with patch.object(self.chat_graph.graph, 'invoke') as mock_invoke:
            mock_invoke.return_value = {
                'final_response': 'Hello! How can I help you?',
                'response_sources': [],
                'response_confidence': 0.9,
                'agent_path': ['safety', 'conversation'],
                'web_search_used': False,
                'crisis_detected': False,
                'total_processing_time': 1.5,
                'token_usage': {},
                'errors': []
            }
            
            result = self.chat_graph.process_message(
                user_id=self.user_id,
                user_message="Hello",
                session_id=self.session_id
            )
            
            self.assertTrue(result['success'])
            self.assertIn('response', result)
            self.assertIn('sources', result)
            self.assertIn('confidence', result)
    
    def test_get_agent_info(self):
        """Test getting agent information."""
        agent_info = self.chat_graph.get_agent_info()
        
        self.assertIsInstance(agent_info, dict)
        self.assertIn('safety', agent_info)
        self.assertIn('conversation', agent_info)
        self.assertIn('knowledge', agent_info)


class TestAIIntegrationViews(TestCase):
    """Test AI integration views."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='password123',
            role='patient'
        )
        self.client.login(email='test@example.com', password='password123')
        self.session = ChatSession.objects.create(
            user=self.user,
            session_id='test_session_123',
            title='Test Chat'
        )
    
    @patch('ai_companion.views.chat_graph.process_message')
    def test_send_message_success(self, mock_process_message):
        """Test successful message sending."""
        mock_process_message.return_value = {
            'success': True,
            'response': 'Hello from AI!',
            'sources': [],
            'confidence': 0.9,
            'agent_path': ['safety', 'conversation'],
            'web_search_used': False,
            'crisis_detected': False
        }
        
        response = self.client.post(
            reverse('ai_companion:send_message'),
            json.dumps({'message': 'Hello AI!'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['response'], 'Hello from AI!')
    
    @patch('ai_companion.views.chat_graph.process_message')
    def test_send_message_error(self, mock_process_message):
        """Test message sending with error."""
        mock_process_message.return_value = {
            'success': False,
            'error': 'Processing failed'
        }
        
        response = self.client.post(
            reverse('ai_companion:send_message'),
            json.dumps({'message': 'Hello AI!'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])  # View handles errors gracefully
        self.assertIn('technical difficulties', data['response'])
    
    def test_chat_view_loads(self):
        """Test chat view loads correctly."""
        response = self.client.get(reverse('ai_companion:chat'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'ai_companion/chat.html')


class TestAIModels(TestCase):
    """Test AI-related models."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            email='test@example.com',
            password='password123',
            role='patient'
        )
        self.session = ChatSession.objects.create(
            user=self.user,
            session_id='test_session_123',
            title='Test Chat'
        )
    
    def test_chat_message_creation(self):
        """Test creating chat message with AI fields."""
        message = ChatMessage.objects.create(
            session=self.session,
            message_type=ChatMessage.MessageType.AI,
            content="Test AI response",
            ai_model="gemini-1.5-pro",
            ai_confidence=0.9,
            referenced_data={"journal": "test"},
            agent_path=["safety", "conversation"],
            web_search_used=False,
            knowledge_sources=["source1", "source2"]
        )
        
        self.assertEqual(message.content, "Test AI response")
        self.assertEqual(message.ai_model, "gemini-1.5-pro")
        self.assertEqual(message.ai_confidence, 0.9)
        self.assertEqual(message.referenced_data["journal"], "test")
        self.assertEqual(message.agent_path, ["safety", "conversation"])
        self.assertFalse(message.web_search_used)
        self.assertEqual(message.knowledge_sources, ["source1", "source2"])
    
    def test_ai_agent_log_creation(self):
        """Test creating AI agent log."""
        log = AIAgentLog.objects.create(
            session=self.session,
            agent_name="test_agent",
            agent_type="safety",
            input_data={"message": "test"},
            output_data={"response": "test response"},
            processing_time_ms=150.5,
            token_usage={"total": 100},
            confidence_score=0.9,
            status="success"
        )
        
        self.assertEqual(log.agent_name, "test_agent")
        self.assertEqual(log.agent_type, "safety")
        self.assertEqual(log.input_data["message"], "test")
        self.assertEqual(log.output_data["response"], "test response")
        self.assertEqual(log.processing_time_ms, 150.5)
        self.assertEqual(log.token_usage["total"], 100)
        self.assertEqual(log.confidence_score, 0.9)
        self.assertEqual(log.status, "success")


if __name__ == '__main__':
    unittest.main()