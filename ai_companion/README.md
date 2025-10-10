# AI Companion for MS Companion

A sophisticated AI-powered companion system designed specifically for people with Multiple Sclerosis (MS). This system uses LangGraph orchestration with multiple specialized agents to provide empathetic support, accurate information, and personalized assistance.

## Architecture Overview

### Multi-Agent System

The AI Companion uses a multi-agent architecture with the following specialized agents:

1. **Safety Agent** - Crisis detection, content moderation, and emergency resource provision
2. **Conversation Agent** - Main orchestrator with empathetic MS support tone
3. **Knowledge Agent** - RAG-based MS knowledge retrieval with source citation
4. **Journal Summarizer Agent** - Analyzes journal entries and extracts patterns
5. **Motivator Agent** - Provides personalized encouragement and goal tracking
6. **Routine Planner Agent** - Suggests daily routines and health tips
7. **Web Search Agent** - Real-time web search when knowledge base insufficient

### Data Access Pattern

- **@-mention system**: Users explicitly reference data (e.g., `@journal:entry-id`, `@symptoms:all`, `@health-data`)
- **Consent-based**: Only access data user explicitly shares via @ mentions
- **Privacy-first**: No automatic data access without user permission

## Key Features

### @-Mention System

Users can reference their personal data using @-mentions:

- `@journal:entry-id` - Specific journal entry
- `@journal:all` - All journal entries
- `@journal:recent` - Last 7 days of journal entries
- `@symptoms:all` - All symptom logs
- `@symptoms:recent` - Recent symptom logs
- `@medications:all` - Medication list
- `@health-data` - Profile health data
- `@profile` - User profile information

### AI Models

- **Primary**: Google Gemini 1.5 Pro
- **Fallback**: OpenAI GPT-4
- **Automatic fallback** on errors or rate limits

### Knowledge Base

Comprehensive MS knowledge base including:
- MS basics and types
- Symptoms and diagnosis
- Treatment options
- Coping strategies
- Medication database
- Emergency resources

## Installation and Setup

### 1. Environment Variables

Add the following to your `.env` file:

```bash
# Gemini API (Primary)
GEMINI_API_KEY=your_gemini_api_key

# OpenAI API (Fallback)
OPENAI_API_KEY=your_openai_api_key

# LangChain Configuration
LANGCHAIN_API_KEY=your_langchain_api_key
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=ms-companion-ai

# Web Search
TAVILY_API_KEY=your_tavily_api_key

# Vector Store
VECTOR_DB_TYPE=chromadb
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Ingest Knowledge Base

```bash
python manage.py ingest_knowledge
```

## Usage

### Basic Chat

```python
from ai_companion.graphs.chat_graph import chat_graph

result = chat_graph.process_message(
    user_id="user123",
    user_message="How can I manage MS fatigue?",
    session_id="session_123"
)

print(result['response'])
```

### With @-Mentions

```python
result = chat_graph.process_message(
    user_id="user123",
    user_message="Analyze my recent symptoms @symptoms:recent",
    session_id="session_123"
)
```

## API Reference

### ChatGraph.process_message()

Process a user message through the multi-agent system.

**Parameters:**
- `user_id` (str): User ID
- `user_message` (str): User's message
- `session_id` (str): Chat session ID
- `user_profile` (dict, optional): User profile data
- `conversation_history` (list, optional): Previous conversation history
- `referenced_data` (dict, optional): Data referenced via @-mentions

**Returns:**
- `dict`: Processing result with response and metadata

### Reference Parser

Parse @-mentions from user messages:

```python
from ai_companion.services.reference_parser import reference_parser

result = reference_parser.parse_message("How am I doing? @journal:recent", user)
```

## Configuration

### Agent Configuration

Each agent can be configured through the base agent class:

```python
from ai_companion.agents.base_agent import BaseAgent

class CustomAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            agent_name="custom",
            system_prompt="Your custom prompt here"
        )
```

### Vector Store Configuration

The vector store can be configured in `settings.py`:

```python
VECTOR_DB_TYPE = 'chromadb'  # or 'pinecone'
PINECONE_API_KEY = 'your_pinecone_key'
PINECONE_ENVIRONMENT = 'your_pinecone_env'
```

## Monitoring and Logging

### Agent Logs

All agent invocations are logged in the `AIAgentLog` model:

```python
from ai_companion.models import AIAgentLog

logs = AIAgentLog.objects.filter(
    agent_name='knowledge',
    status='success'
).order_by('-started_at')
```

### Performance Metrics

The system tracks:
- Processing time per agent
- Token usage by model
- Confidence scores
- Error rates
- User satisfaction ratings

## Safety and Compliance

### Crisis Detection

The safety agent automatically detects:
- Suicidal ideation
- Severe distress indicators
- Crisis situations

### Emergency Resources

When crisis is detected, the system provides:
- National Suicide Prevention Lifeline: 988
- Crisis Text Line: Text HOME to 741741
- Emergency Services: 911

### Privacy Protection

- No automatic data access
- User consent required for all data sharing
- Audit logging of all data access
- GDPR/HIPAA compliance considerations

## Development

### Adding New Agents

1. Create agent class inheriting from `BaseAgent`
2. Implement the `process()` method
3. Add agent to the chat graph
4. Update routing logic

### Testing

```bash
python manage.py test ai_companion
```

### Debugging

Enable LangSmith tracing:

```python
LANGCHAIN_TRACING_V2 = True
LANGCHAIN_PROJECT = 'ms-companion-ai'
```

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all dependencies are installed
2. **API Key Errors**: Check environment variables
3. **Vector Store Errors**: Run knowledge ingestion command
4. **Memory Issues**: Check Redis configuration

### Logs

Check Django logs for detailed error information:

```bash
tail -f logs/django.log
```

## Contributing

1. Follow the existing code structure
2. Add tests for new features
3. Update documentation
4. Ensure safety and privacy compliance

## License

This project is part of the MS Companion system. See the main project license for details.
