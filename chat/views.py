"""
REST API views for chat functionality.
"""

from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db.models import Q
from .models import ChatRoom, ChatMessage
from .serializers import ChatRoomSerializer, ChatMessageSerializer
from django.contrib.auth import get_user_model
from authentication.models import CaregiverLink, ClinicianLink

User = get_user_model()


class ChatRoomListView(generics.ListAPIView):
    """
    List all chat rooms for the authenticated user.
    """
    serializer_class = ChatRoomSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get chat rooms where the user is a participant."""
        user = self.request.user
        return ChatRoom.objects.filter(
            Q(participant_1=user) | Q(participant_2=user)
        ).order_by('-last_message_at')


class ChatMessageListView(generics.ListAPIView):
    """
    Retrieve paginated message history for a specific chat room.
    """
    serializer_class = ChatMessageSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Get messages for the specified chat room."""
        room_id = self.kwargs['room_id']
        room = get_object_or_404(ChatRoom, id=room_id)
        
        # Ensure user is a participant in this room
        user = self.request.user
        if room.participant_1 != user and room.participant_2 != user:
            return ChatMessage.objects.none()
        
        return ChatMessage.objects.filter(room=room).order_by('timestamp')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_messages_read(request, room_id):
    """
    Mark all messages in a chat room as read for the current user.
    """
    room = get_object_or_404(ChatRoom, id=room_id)
    user = request.user
    
    # Ensure user is a participant in this room
    if room.participant_1 != user and room.participant_2 != user:
        return Response(
            {'error': 'You do not have permission to access this chat room.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Mark messages as read (excluding messages sent by the current user)
    updated_count = ChatMessage.objects.filter(
        room=room,
        is_read=False
    ).exclude(
        sender=user
    ).update(is_read=True)
    
    return Response({
        'message': f'Marked {updated_count} messages as read.',
        'updated_count': updated_count
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_linked_users(request):
    """
    Get list of users that the current user can chat with.
    """
    user = request.user
    linked_users = []
    
    if user.role == 'patient':
        # Get linked caregivers
        caregiver_links = CaregiverLink.objects.filter(
            patient=user,
            status='active'
        ).select_related('caregiver')
        
        for link in caregiver_links:
            linked_users.append({
                'id': str(link.caregiver.id),
                'email': link.caregiver.email,
                'first_name': getattr(link.caregiver, 'first_name', ''),
                'last_name': getattr(link.caregiver, 'last_name', ''),
                'role': link.caregiver.role,
                'relationship': link.relationship,
                'link_type': 'caregiver'
            })
        
        # Get linked clinicians
        clinician_links = ClinicianLink.objects.filter(
            patient=user,
            status='active'
        ).select_related('clinician')
        
        for link in clinician_links:
            linked_users.append({
                'id': str(link.clinician.id),
                'email': link.clinician.email,
                'first_name': getattr(link.clinician, 'first_name', ''),
                'last_name': getattr(link.clinician, 'last_name', ''),
                'role': link.clinician.role,
                'relationship': link.relationship,
                'link_type': 'clinician'
            })
    
    elif user.role == 'caregiver':
        # Get linked patients
        patient_links = CaregiverLink.objects.filter(
            caregiver=user,
            status='active'
        ).select_related('patient')
        
        for link in patient_links:
            linked_users.append({
                'id': str(link.patient.id),
                'email': link.patient.email,
                'first_name': getattr(link.patient, 'first_name', ''),
                'last_name': getattr(link.patient, 'last_name', ''),
                'role': link.patient.role,
                'relationship': link.relationship,
                'link_type': 'patient'
            })
    
    elif user.role == 'clinician':
        # Get linked patients
        patient_links = ClinicianLink.objects.filter(
            clinician=user,
            status='active'
        ).select_related('patient')
        
        for link in patient_links:
            linked_users.append({
                'id': str(link.patient.id),
                'email': link.patient.email,
                'first_name': getattr(link.patient, 'first_name', ''),
                'last_name': getattr(link.patient, 'last_name', ''),
                'role': link.patient.role,
                'relationship': link.relationship,
                'link_type': 'patient'
            })
    
    return Response({
        'linked_users': linked_users,
        'count': len(linked_users)
    })
