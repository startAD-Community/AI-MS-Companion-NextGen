"""
WebSocket consumers for real-time chat functionality.
"""

import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework.authtoken.models import Token
from .models import ChatRoom, ChatMessage
from authentication.models import CaregiverLink, ClinicianLink, User

logger = logging.getLogger(__name__)


class ChatConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for handling real-time chat messages.
    """
    
    async def connect(self):
        """Handle WebSocket connection."""
        self.other_user_id = self.scope['url_route']['kwargs']['other_user_id']
        self.user = self.scope['user']
        
        # Reject connection if user is not authenticated
        if isinstance(self.user, AnonymousUser):
            await self.close()
            return
        
        # Validate that users can chat (are linked)
        if not await self.validate_chat_permission():
            await self.close()
            return
        
        # Get or create chat room
        self.room = await self.get_or_create_room()
        if not self.room:
            await self.close()
            return
        
        # Join room group
        self.room_group_name = f'chat_{self.room.id}'
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        logger.info(f"User {self.user.email} connected to chat room {self.room.id}")
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
        logger.info(f"User {self.user.email} disconnected from chat")
    
    async def receive(self, text_data):
        """Handle incoming WebSocket message."""
        try:
            text_data_json = json.loads(text_data)
            message = text_data_json.get('message', '').strip()
            
            if not message:
                return
            
            # Save message to database
            chat_message = await self.save_message(message)
            
            # Send message to room group
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': {
                        'id': str(chat_message.id),
                        'sender': {
                            'id': str(chat_message.sender.id),
                            'email': chat_message.sender.email,
                            'first_name': getattr(chat_message.sender, 'first_name', ''),
                        },
                        'message': chat_message.message,
                        'timestamp': chat_message.timestamp.isoformat(),
                        'is_read': chat_message.is_read,
                    }
                }
            )
            
        except json.JSONDecodeError:
            logger.error("Invalid JSON received from WebSocket")
        except Exception as e:
            logger.error(f"Error processing WebSocket message: {e}")
    
    async def chat_message(self, event):
        """Send message to WebSocket."""
        message = event['message']
        
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'message',
            'data': message
        }))
    
    @database_sync_to_async
    def validate_chat_permission(self):
        """Validate that the current user can chat with the other user."""
        try:
            other_user = User.objects.get(id=self.other_user_id)
        except User.DoesNotExist:
            return False
        
        # Check if users are linked via CaregiverLink or ClinicianLink
        if self.user.role == 'patient':
            # Patient can chat with linked caregivers or clinicians
            caregiver_link = CaregiverLink.objects.filter(
                patient=self.user,
                caregiver=other_user,
                status='active'
            ).exists()
            
            clinician_link = ClinicianLink.objects.filter(
                patient=self.user,
                clinician=other_user,
                status='active'
            ).exists()
            
            return caregiver_link or clinician_link
            
        elif self.user.role in ['caregiver', 'clinician']:
            # Caregiver/Clinician can chat with linked patients
            if other_user.role == 'patient':
                if self.user.role == 'caregiver':
                    return CaregiverLink.objects.filter(
                        patient=other_user,
                        caregiver=self.user,
                        status='active'
                    ).exists()
                elif self.user.role == 'clinician':
                    return ClinicianLink.objects.filter(
                        patient=other_user,
                        clinician=self.user,
                        status='active'
                    ).exists()
        
        return False
    
    @database_sync_to_async
    def get_or_create_room(self):
        """Get or create a chat room between the two users."""
        try:
            other_user = User.objects.get(id=self.other_user_id)
        except User.DoesNotExist:
            return None
        
        # Try to find existing room
        room = ChatRoom.objects.filter(
            participant_1=self.user,
            participant_2=other_user
        ).first()
        
        if not room:
            room = ChatRoom.objects.filter(
                participant_1=other_user,
                participant_2=self.user
            ).first()
        
        # Create room if it doesn't exist
        if not room:
            room = ChatRoom.objects.create(
                participant_1=self.user,
                participant_2=other_user
            )
            logger.info(f"Created new chat room {room.id} between {self.user.email} and {other_user.email}")
        
        return room
    
    @database_sync_to_async
    def save_message(self, message):
        """Save message to database."""
        return ChatMessage.objects.create(
            room=self.room,
            sender=self.user,
            message=message
        )
