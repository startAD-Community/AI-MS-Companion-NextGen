"""
AI Companion views for MS Companion.
"""

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from .models import ChatSession, ChatMessage, MotivationalNudge
import json
import uuid


@login_required
def chat(request):
    """AI chat interface."""
    # Get or create active chat session
    session, created = ChatSession.objects.get_or_create(
        user=request.user,
        status=ChatSession.SessionStatus.ACTIVE,
        defaults={
            'session_id': str(uuid.uuid4()),
            'title': f"Chat {timezone.now().strftime('%Y-%m-%d %H:%M')}"
        }
    )
    
    # Get recent messages
    messages = ChatMessage.objects.filter(session=session).order_by('created_at')[:50]
    
    context = {
        'session': session,
        'messages': messages,
    }
    
    return render(request, 'ai_companion/chat.html', context)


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
            status=ChatSession.SessionStatus.ACTIVE,
            defaults={
                'session_id': str(uuid.uuid4()),
                'title': f"Chat {timezone.now().strftime('%Y-%m-%d %H:%M')}"
            }
        )
        
        # Create user message
        user_message = ChatMessage.objects.create(
            session=session,
            message_type=ChatMessage.MessageType.USER,
            content=message_content
        )
        
        # Update session message count
        session.message_count += 1
        session.save()
        
        # Generate AI response using LangGraph system
        ai_response = generate_ai_response(message_content, request.user)
        
        # Create AI message with enhanced metadata
        ai_message = ChatMessage.objects.create(
            session=session,
            message_type=ChatMessage.MessageType.AI,
            content=ai_response,
            ai_model='gemini-1.5-pro',  # Will be updated with actual model used
            ai_confidence=0.8,  # Will be updated with actual confidence
            web_search_used=False,  # Will be updated based on processing
            knowledge_sources=[]  # Will be updated with actual sources
        )
        
        return JsonResponse({
            'success': True,
            'response': ai_response,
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
def nudge_detail(request, nudge_id):
    """View specific nudge details."""
    nudge = get_object_or_404(MotivationalNudge, id=nudge_id, user=request.user)
    
    context = {
        'nudge': nudge,
    }
    
    return render(request, 'ai_companion/nudge_detail.html', context)