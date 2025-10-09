"""
Template-based views for chat functionality.
"""

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db.models import Q
from django.conf import settings
from .models import ChatRoom, ChatMessage
from django.contrib.auth import get_user_model
from authentication.models import CaregiverLink, ClinicianLink

User = get_user_model()


@login_required
def chat_list_view(request):
    """
    Display all chat conversations for the authenticated user and available users to start conversations with.
    """
    user = request.user
    
    # Get all chat rooms for the user
    chat_rooms = ChatRoom.objects.filter(
        Q(participant_1=user) | Q(participant_2=user)
    ).order_by('-last_message_at')
    
    # Add context for each room
    rooms_with_context = []
    for room in chat_rooms:
        other_participant = room.get_other_participant(user)
        last_message = room.messages.last()
        unread_count = room.get_unread_count(user)
        
        rooms_with_context.append({
            'room': room,
            'other_participant': other_participant,
            'last_message': last_message,
            'unread_count': unread_count
        })
    
    # Get available users to start conversations with
    available_users = []
    
    if user.role == 'patient':
        # Patients can message their caregivers and clinicians
        # Get caregivers
        caregiver_links = CaregiverLink.objects.filter(
            patient=user,
            status='active'
        ).select_related('caregiver')
        for link in caregiver_links:
            available_users.append({
                'user': link.caregiver,
                'relationship': link.relationship,
                'relationship_type': 'caregiver'
            })
        
        # Get clinicians
        clinician_links = ClinicianLink.objects.filter(
            patient=user,
            status='active'
        ).select_related('clinician')
        for link in clinician_links:
            available_users.append({
                'user': link.clinician,
                'relationship': link.relationship,
                'relationship_type': 'clinician'
            })
    
    elif user.role == 'caregiver':
        # Caregivers can message their patients
        caregiver_links = CaregiverLink.objects.filter(
            caregiver=user,
            status='active'
        ).select_related('patient')
        for link in caregiver_links:
            available_users.append({
                'user': link.patient,
                'relationship': link.relationship,
                'relationship_type': 'patient'
            })
    
    elif user.role == 'clinician':
        # Clinicians can message their patients
        clinician_links = ClinicianLink.objects.filter(
            clinician=user,
            status='active'
        ).select_related('patient')
        for link in clinician_links:
            available_users.append({
                'user': link.patient,
                'relationship': link.relationship,
                'relationship_type': 'patient'
            })
    
    # Filter out users who already have chat rooms
    existing_user_ids = set()
    for room_data in rooms_with_context:
        existing_user_ids.add(room_data['other_participant'].id)
    
    # Only show users who don't already have conversations
    available_users = [
        user_data for user_data in available_users 
        if user_data['user'].id not in existing_user_ids
    ]
    
    context = {
        'chat_rooms': rooms_with_context,
        'available_users': available_users,
        'user_role': user.role
    }
    
    return render(request, 'chat/chat_list.html', context)


@login_required
def chat_room_view(request, other_user_id):
    """
    Display chat interface with a specific user.
    """
    user = request.user
    
    try:
        other_user = User.objects.get(id=other_user_id)
    except User.DoesNotExist:
        return render(request, 'chat/chat_error.html', {
            'error': 'User not found.'
        })
    
    # Validate that users can chat
    can_chat = False
    relationship = None
    
    if user.role == 'patient':
        # Check caregiver link
        caregiver_link = CaregiverLink.objects.filter(
            patient=user,
            caregiver=other_user,
            status='active'
        ).first()
        
        if caregiver_link:
            can_chat = True
            relationship = caregiver_link.relationship
        
        # Check clinician link
        if not can_chat:
            clinician_link = ClinicianLink.objects.filter(
                patient=user,
                clinician=other_user,
                status='active'
            ).first()
            
            if clinician_link:
                can_chat = True
                relationship = clinician_link.relationship
    
    elif user.role == 'caregiver':
        caregiver_link = CaregiverLink.objects.filter(
            caregiver=user,
            patient=other_user,
            status='active'
        ).first()
        
        if caregiver_link:
            can_chat = True
            relationship = caregiver_link.relationship
    
    elif user.role == 'clinician':
        clinician_link = ClinicianLink.objects.filter(
            clinician=user,
            patient=other_user,
            status='active'
        ).first()
        
        if clinician_link:
            can_chat = True
            relationship = clinician_link.relationship
    
    if not can_chat:
        return render(request, 'chat/chat_error.html', {
            'error': 'You are not authorized to chat with this user.'
        })
    
    # Get or create chat room
    room = ChatRoom.objects.filter(
        participant_1=user,
        participant_2=other_user
    ).first()
    
    if not room:
        room = ChatRoom.objects.filter(
            participant_1=other_user,
            participant_2=user
        ).first()
    
    if not room:
        room = ChatRoom.objects.create(
            participant_1=user,
            participant_2=other_user
        )
    
    # Get recent messages
    messages = ChatMessage.objects.filter(room=room).order_by('timestamp')[:50]
    
    context = {
        'room': room,
        'other_user': other_user,
        'relationship': relationship,
        'messages': messages,
        'user_role': user.role,
        'websocket_port': getattr(settings, 'WEBSOCKET_PORT', '9000')
    }
    
    # Determine template based on user role
    template_name = f'roles/{user.role}/chat.html'
    
    return render(request, template_name, context)


@login_required
@require_http_methods(["GET"])
def get_chat_rooms_api(request):
    """
    API endpoint to get chat rooms for AJAX requests.
    """
    user = request.user
    
    # Get all chat rooms for the user
    chat_rooms = ChatRoom.objects.filter(
        Q(participant_1=user) | Q(participant_2=user)
    ).order_by('-last_message_at')
    
    rooms_data = []
    for room in chat_rooms:
        other_participant = room.get_other_participant(user)
        last_message = room.messages.last()
        unread_count = room.get_unread_count(user)
        
        rooms_data.append({
            'id': str(room.id),
            'other_participant': {
                'id': str(other_participant.id),
                'email': other_participant.email,
                'first_name': getattr(other_participant, 'first_name', ''),
                'last_name': getattr(other_participant, 'last_name', ''),
                'role': other_participant.role,
            },
            'last_message': {
                'id': str(last_message.id),
                'message': last_message.message,
                'timestamp': last_message.timestamp.isoformat(),
                'sender': {
                    'id': str(last_message.sender.id),
                    'email': last_message.sender.email,
                }
            } if last_message else None,
            'unread_count': unread_count,
            'last_message_at': room.last_message_at.isoformat()
        })
    
    return JsonResponse({
        'chat_rooms': rooms_data,
        'count': len(rooms_data)
    })
