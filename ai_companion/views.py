"""
AI Companion views for MS Companion.
"""

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.utils.safestring import mark_safe
from .models import ChatSession, ChatMessage, MotivationalNudge, AIContextPreferences
import json
import uuid
import logging
import markdown2
import bleach

logger = logging.getLogger(__name__)


def format_ai_response(content: str) -> str:
    """
    Format AI response content with markdown and sanitization.
    
    Args:
        content: Raw AI response content
        
    Returns:
        Formatted HTML content
    """
    if not content:
        return ""
    
    # Convert markdown to HTML
    html = markdown2.markdown(
        content,
        extras=[
            'fenced-code-blocks',
            'tables',
            'break-on-newline',
            'header-ids',
            'task-lists'
        ]
    )
    
    # Sanitize HTML to prevent XSS
    allowed_tags = [
        'p', 'br', 'strong', 'em', 'b', 'i', 'u', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
        'ul', 'ol', 'li', 'blockquote', 'code', 'pre', 'a', 'img', 'table', 'thead',
        'tbody', 'tr', 'th', 'td', 'div', 'span', 'hr', 'del', 'ins', 'mark'
    ]
    
    allowed_attributes = {
        'a': ['href', 'title', 'target'],
        'img': ['src', 'alt', 'title', 'width', 'height'],
        'table': ['class'],
        'th': ['scope'],
        'td': ['colspan', 'rowspan'],
        'div': ['class'],
        'span': ['class'],
        'h1': ['id'], 'h2': ['id'], 'h3': ['id'], 'h4': ['id'], 'h5': ['id'], 'h6': ['id']
    }
    
    sanitized_html = bleach.clean(
        html,
        tags=allowed_tags,
        attributes=allowed_attributes,
        strip=True
    )
    
    return mark_safe(sanitized_html)


@login_required
def chat(request):
    """AI chat interface."""
    # Get or create active chat session
    session, created = ChatSession.objects.get_or_create(
        user=request.user,
        is_active=True,
        defaults={
            'title': f"Chat {timezone.now().strftime('%Y-%m-%d %H:%M')}"
        }
    )
    
    # Get recent messages
    messages = ChatMessage.objects.filter(session=session).order_by('created_at')[:50]
    
    # Get or create AI context preferences
    preferences, created = AIContextPreferences.objects.get_or_create(
        user=request.user,
        defaults={
            'journal_access_enabled': False,
            'symptoms_access_enabled': False,
            'medications_access_enabled': False,
            'profile_access_enabled': True
        }
    )
    
    context = {
        'session': session,
        'messages': messages,
        'user': request.user,
    }
    
    return render(request, 'ai_companion/chat.html', context)


@login_required
def chat_test(request):
    """Simplified chat test page for debugging."""
    return render(request, 'ai_companion/chat_test.html')


@login_required
@csrf_exempt
def send_message(request):
    """Send message to AI companion."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'})
    
    try:
        data = json.loads(request.body)
        message_content = data.get('message', '').strip()
        
        if not message_content:
            return JsonResponse({'success': False, 'error': 'Message cannot be empty'})
        
        # Get or create active chat session
        session, created = ChatSession.objects.get_or_create(
            user=request.user,
            is_active=True,
            defaults={
                'title': f"Chat {timezone.now().strftime('%Y-%m-%d %H:%M')}"
            }
        )
        
        # Create user message
        user_message = ChatMessage.objects.create(
            session=session,
            message_type=ChatMessage.MessageType.USER,
            content=message_content
        )
        
        # Generate AI response using LangGraph system
        ai_response = generate_ai_response(message_content, request.user)
        
        # Format AI response with markdown
        formatted_response = format_ai_response(ai_response)
        
        # Create AI message with enhanced metadata
        ai_message = ChatMessage.objects.create(
            session=session,
            message_type=ChatMessage.MessageType.AI,
            content=formatted_response,
            ai_model='gpt-4o-mini',  # Updated model name
            ai_confidence=0.8,  # Will be updated with actual confidence
            web_search_used=False,  # Will be updated based on processing
            knowledge_sources=[]  # Will be updated with actual sources
        )
        
        return JsonResponse({
            'success': True,
            'response': formatted_response,
            'message_id': ai_message.id
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


def generate_ai_response(message, user):
    """
    Generate AI response using the LangGraph multi-agent system.
    This integrates with the new AI architecture.
    """
    try:
        from ai_companion.graphs.chat_graph import chat_graph
        from ai_companion.services.reference_parser import reference_parser
        import logging
        
        logger = logging.getLogger(__name__)
        
        # Parse @-mentions and get referenced data
        parsed_result = reference_parser.parse_message(message, user)
        referenced_data = parsed_result.get('referenced_data', {})
        
        # If user is asking about health/symptoms and no data is referenced, auto-fetch recent data
        health_keywords = ['symptom', 'health', 'pain', 'fatigue', 'mood', 'energy', 'medication', 'treatment', 'how am i', 'how are you', 'status', 'feeling']
        is_health_question = any(keyword in message.lower() for keyword in health_keywords)
        
        if is_health_question and not referenced_data:
            # Auto-fetch recent data for health analysis
            from ai_companion.models import AIContextPreferences
            preferences, _ = AIContextPreferences.objects.get_or_create(
                user=user,
                defaults={
                    'journal_access_enabled': True,
                    'symptoms_access_enabled': True,
                    'medications_access_enabled': True,
                    'profile_access_enabled': True
                }
            )
            
            # Fetch recent data automatically
            auto_data = {
                'journals': [],
                'symptoms': [],
                'medications': [],
                'profile': {}
            }
            
            # Get recent journal entries (last 7 days)
            from journaling.models import JournalEntry
            from django.utils import timezone
            from datetime import timedelta
            
            recent_journals = JournalEntry.objects.filter(
                user=user,
                created_at__gte=timezone.now() - timedelta(days=7)
            ).order_by('-created_at')[:5]
            
            for journal in recent_journals:
                auto_data['journals'].append({
                    'id': str(journal.id),
                    'content': journal.content,
                    'mood_level': journal.mood_level,
                    'energy_level': journal.energy_level,
                    'date': journal.entry_date.isoformat() if journal.entry_date else journal.created_at.date().isoformat(),
                    'symptoms_mentioned': getattr(journal, 'symptoms_mentioned', [])
                })
            
            # Get recent symptom entries (last 7 days)
            from journaling.models import SymptomEntry
            recent_symptoms = SymptomEntry.objects.filter(
                user=user,
                created_at__gte=timezone.now() - timedelta(days=7)
            ).order_by('-created_at')[:10]
            
            for symptom in recent_symptoms:
                auto_data['symptoms'].append({
                    'id': str(symptom.id),
                    'symptom_type': symptom.symptom_type,
                    'severity': symptom.severity,
                    'description': symptom.description,
                    'triggers': getattr(symptom, 'triggers', []),
                    'date': symptom.created_at.date().isoformat()
                })
            
            # Get recent medications
            from journaling.models import Medication
            recent_meds = Medication.objects.filter(
                user=user,
                created_at__gte=timezone.now() - timedelta(days=7)
            ).order_by('-created_at')[:5]
            
            for med in recent_meds:
                auto_data['medications'].append({
                    'id': str(med.id),
                    'name': med.name,
                    'dosage': med.dosage,
                    'frequency': med.frequency,
                    'is_active': med.is_active,
                    'date': med.created_at.date().isoformat()
                })
            
            # Get user profile
            if hasattr(user, 'profile'):
                auto_data['profile'] = {
                    'ms_type': user.profile.ms_type or 'Not specified',
                    'diagnosis_date': user.profile.diagnosis_date.isoformat() if user.profile.diagnosis_date else None,
                    'current_medications': getattr(user.profile, 'current_medications', []),
                    'symptoms_experienced': getattr(user.profile, 'symptoms_experienced', [])
                }
            
            # Use auto-fetched data
            referenced_data = auto_data
        
        # Get user profile
        user_profile = None
        if hasattr(user, 'profile'):
            user_profile = {
                'role': user.role,
                'ms_type': user.profile.ms_type if user.profile.ms_type else 'Not specified',
                'language': user.profile.language if user.profile.language else 'en',
                'daily_goals': user.profile.daily_goals if user.profile.daily_goals else None
            }
        
        # Get conversation history (last 10 messages)
        recent_messages = ChatMessage.objects.filter(
            session__user=user
        ).order_by('-created_at')[:10]
        
        conversation_history = []
        for msg in reversed(recent_messages):
            conversation_history.append({
                'role': 'user' if msg.message_type == 'user' else 'assistant',
                'content': msg.content
            })
        
        # Process through LangGraph
        result = chat_graph.process_message(
            user_id=str(user.id),
            user_message=message,
            session_id=f"session_{user.id}",
            user_profile=user_profile,
            conversation_history=conversation_history,
            referenced_data=referenced_data
        )
        
        if result['success']:
            return result['response']
        else:
            logger.error(f"AI processing failed: {result.get('error', 'Unknown error')}")
            return "I apologize, but I'm experiencing technical difficulties. Please try again."
            
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error in generate_ai_response: {e}")
        return "I'm here to support you on your MS journey. How can I help you today?"


@login_required
def nudges(request):
    """View motivational nudges."""
    nudges = MotivationalNudge.objects.filter(
        user=request.user
    ).order_by('-scheduled_for')
    
    context = {
        'nudges': nudges,
    }
    
    return render(request, 'ai_companion/nudges.html', context)


@login_required
@csrf_exempt
def update_context_settings(request):
    """Update AI context preferences for user."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'})
    
    try:
        data = json.loads(request.body)
        
        # Get or create user's context preferences
        preferences, created = AIContextPreferences.objects.get_or_create(
            user=request.user,
            defaults={
                'journal_access_enabled': False,
                'symptoms_access_enabled': False,
                'medications_access_enabled': False,
                'profile_access_enabled': True
            }
        )
        
        # Update preferences
        preferences.journal_access_enabled = data.get('journal_access_enabled', False)
        preferences.symptoms_access_enabled = data.get('symptoms_access_enabled', False)
        preferences.medications_access_enabled = data.get('medications_access_enabled', False)
        preferences.profile_access_enabled = data.get('profile_access_enabled', True)
        preferences.auto_summarize_data = data.get('auto_summarize_data', True)
        preferences.include_metadata = data.get('include_metadata', True)
        preferences.data_retention_days = data.get('data_retention_days', 30)
        
        preferences.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Context settings updated successfully'
        })
        
    except Exception as e:
        logger.error(f"Error updating context settings: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
def load_more_messages(request, session_id):
    """Load more messages for a chat session with pagination."""
    try:
        session = get_object_or_404(ChatSession, id=session_id, user=request.user)
        
        # Get pagination parameters
        before_message_id = request.GET.get('before_message_id')
        limit = int(request.GET.get('limit', 50))
        
        # Build query
        messages_query = ChatMessage.objects.filter(session=session)
        
        if before_message_id:
            try:
                before_message = ChatMessage.objects.get(id=before_message_id, session=session)
                messages_query = messages_query.filter(created_at__lt=before_message.created_at)
            except ChatMessage.DoesNotExist:
                pass
        
        # Get messages
        messages = messages_query.order_by('-created_at')[:limit]
        
        # Format messages for JSON response
        formatted_messages = []
        for message in messages:
            formatted_messages.append({
                'id': str(message.id),
                'message_type': message.message_type,
                'content': message.content,
                'created_at': message.created_at.isoformat(),
                'ai_model': message.ai_model,
                'ai_confidence': message.ai_confidence,
                'user_rating': message.user_rating,
                'knowledge_sources': message.knowledge_sources or [],
                'web_search_used': message.web_search_used
            })
        
        return JsonResponse({
            'success': True,
            'messages': formatted_messages,
            'has_more': len(formatted_messages) == limit,
            'total_loaded': len(formatted_messages)
        })
        
    except Exception as e:
        logger.error(f"Error loading more messages: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })