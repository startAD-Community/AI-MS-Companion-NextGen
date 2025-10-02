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
        
        # Generate AI response (placeholder for now)
        ai_response = generate_ai_response(message_content, request.user)
        
        # Create AI message
        ai_message = ChatMessage.objects.create(
            session=session,
            message_type=ChatMessage.MessageType.AI,
            content=ai_response,
            ai_model='gpt-3.5-turbo',  # Placeholder
            ai_confidence=0.85  # Placeholder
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
    Generate AI response based on user message.
    This is a placeholder implementation.
    In production, this would integrate with OpenAI or similar service.
    """
    message_lower = message.lower()
    
    # Simple keyword-based responses
    if 'hello' in message_lower or 'hi' in message_lower:
        return "Hello! I'm your AI companion for MS support. How are you feeling today? I'm here to help with any questions about MS, provide motivation, or just listen."
    
    elif 'symptom' in message_lower:
        return "I understand you're asking about symptoms. Common MS symptoms include fatigue, numbness, weakness, vision problems, and coordination issues. It's important to track these in your journal and discuss them with your healthcare provider. Would you like me to help you log your current symptoms?"
    
    elif 'fatigue' in message_lower or 'tired' in message_lower:
        return "Fatigue is one of the most common symptoms of MS. Here are some tips that might help:\n\n• Pace yourself throughout the day\n• Take regular breaks\n• Stay hydrated\n• Get adequate sleep\n• Consider gentle exercise like yoga or walking\n• Talk to your doctor about energy management strategies\n\nHow has fatigue been affecting you lately?"
    
    elif 'exercise' in message_lower or 'workout' in message_lower:
        return "Exercise can be very beneficial for MS patients! Here are some safe options:\n\n• Swimming or water aerobics (great for joint support)\n• Yoga or tai chi (improves balance and flexibility)\n• Walking or light jogging\n• Stationary cycling\n• Resistance training with light weights\n\nAlways consult with your healthcare provider before starting any new exercise routine. What type of physical activity interests you?"
    
    elif 'medication' in message_lower or 'treatment' in message_lower:
        return "MS treatments have come a long way! There are various disease-modifying therapies (DMTs) available that can help slow disease progression and reduce relapses. It's important to work closely with your neurologist to find the right treatment plan for you.\n\nRemember to:\n• Take medications as prescribed\n• Report any side effects to your doctor\n• Keep track of how you feel in your journal\n• Don't hesitate to ask questions about your treatment\n\nAre you currently on any MS medications?"
    
    elif 'mood' in message_lower or 'depressed' in message_lower or 'anxious' in message_lower:
        return "It's completely normal to experience mood changes when living with MS. You're not alone in this journey. Here are some strategies that might help:\n\n• Practice mindfulness or meditation\n• Stay connected with friends and family\n• Consider talking to a mental health professional\n• Join MS support groups\n• Keep a gratitude journal\n• Maintain a routine that includes activities you enjoy\n\nHow are you feeling emotionally today? I'm here to listen and support you."
    
    elif 'motivation' in message_lower or 'encouragement' in message_lower:
        return "You are incredibly strong and resilient! Living with MS takes courage every single day, and you're doing an amazing job. Remember:\n\n• Every small step forward is progress\n• You're not defined by your condition\n• It's okay to have difficult days\n• You have the strength to overcome challenges\n• Your journey is unique and valuable\n\nWhat's one thing you're proud of accomplishing recently? I'd love to celebrate it with you!"
    
    elif 'help' in message_lower or 'support' in message_lower:
        return "I'm here to help you in any way I can! I can assist with:\n\n• Answering questions about MS\n• Providing motivation and encouragement\n• Helping you track symptoms and mood\n• Suggesting coping strategies\n• Offering emotional support\n• Helping you understand your journal insights\n\nWhat specific area would you like help with today?"
    
    else:
        return "Thank you for sharing that with me. I'm here to support you on your MS journey. Whether you have questions about symptoms, need motivation, want to discuss treatments, or just need someone to listen, I'm here for you. What's on your mind today?"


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