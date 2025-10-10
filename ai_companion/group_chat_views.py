"""
Group Chat Views for AI Companion

Handles group chat functionality, public availability, and caregiver/clinician discovery.
"""

import json
import logging
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.core.paginator import Paginator

from .models import ChatSession, GroupChatParticipant, PublicAvailability, PushNotification
from .services.notification_service import notification_service
from authentication.models import User

logger = logging.getLogger(__name__)


@login_required
def group_chat_list(request):
    """List all group chats for the current user."""
    try:
        # Get user's group chats
        group_chats = ChatSession.objects.filter(
            participants=request.user,
            is_group_chat=True,
            is_active=True
        ).order_by('-last_activity')
        
        # Get recent messages for each chat
        chat_data = []
        for chat in group_chats:
            recent_message = chat.messages.filter(
                message_type__in=['user', 'ai']
            ).order_by('-created_at').first()
            
            unread_count = chat.messages.filter(
                message_type='user',
                sender__isnull=False,
                created_at__gt=request.user.last_login or chat.created_at
            ).exclude(sender=request.user).count()
            
            chat_data.append({
                'id': str(chat.id),
                'name': chat.group_name or 'Unnamed Group',
                'description': chat.group_description,
                'participant_count': chat.participants.count(),
                'recent_message': recent_message.content[:100] + '...' if recent_message and len(recent_message.content) > 100 else recent_message.content if recent_message else '',
                'recent_message_time': recent_message.created_at.isoformat() if recent_message else None,
                'unread_count': unread_count,
                'last_activity': chat.last_activity.isoformat()
            })
        
        return JsonResponse({
            'success': True,
            'group_chats': chat_data
        })
        
    except Exception as e:
        logger.error(f"Error listing group chats: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_http_methods(["POST"])
def create_group_chat(request):
    """Create a new group chat."""
    try:
        data = json.loads(request.body)
        
        group_name = data.get('group_name', '')
        group_description = data.get('group_description', '')
        participant_ids = data.get('participant_ids', [])
        
        if not group_name:
            return JsonResponse({
                'success': False,
                'error': 'Group name is required'
            })
        
        with transaction.atomic():
            # Create group chat session
            group_chat = ChatSession.objects.create(
                user=request.user,  # Creator is the primary user
                title=group_name,
                session_type=ChatSession.SessionType.GROUP,
                is_group_chat=True,
                group_name=group_name,
                group_description=group_description
            )
            
            # Add creator as admin
            GroupChatParticipant.objects.create(
                session=group_chat,
                user=request.user,
                role=GroupChatParticipant.ParticipantRole.ADMIN,
                can_send_messages=True,
                can_add_participants=True,
                can_remove_participants=True,
                can_manage_session=True
            )
            
            # Add other participants
            for participant_id in participant_ids:
                try:
                    participant = User.objects.get(id=participant_id)
                    GroupChatParticipant.objects.create(
                        session=group_chat,
                        user=participant,
                        role=GroupChatParticipant.ParticipantRole.MEMBER,
                        can_send_messages=True
                    )
                    
                    # Send invitation notification
                    notification_service.create_group_invite_notification(
                        user_id=participant_id,
                        session_id=str(group_chat.id),
                        inviter_name=request.user.get_full_name() or request.user.email,
                        group_name=group_name
                    )
                    
                except User.DoesNotExist:
                    logger.warning(f"User {participant_id} not found for group chat")
                    continue
        
        return JsonResponse({
            'success': True,
            'group_chat_id': str(group_chat.id),
            'message': 'Group chat created successfully'
        })
        
    except Exception as e:
        logger.error(f"Error creating group chat: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_http_methods(["POST"])
def add_group_participant(request, session_id):
    """Add a participant to a group chat."""
    try:
        data = json.loads(request.body)
        participant_id = data.get('participant_id')
        
        if not participant_id:
            return JsonResponse({
                'success': False,
                'error': 'Participant ID is required'
            })
        
        # Get the group chat
        group_chat = get_object_or_404(
            ChatSession,
            id=session_id,
            is_group_chat=True,
            participants=request.user
        )
        
        # Check if user has permission to add participants
        participant = GroupChatParticipant.objects.get(
            session=group_chat,
            user=request.user
        )
        
        if not participant.can_add_participants:
            return JsonResponse({
                'success': False,
                'error': 'You do not have permission to add participants'
            })
        
        # Add new participant
        new_participant = User.objects.get(id=participant_id)
        GroupChatParticipant.objects.create(
            session=group_chat,
            user=new_participant,
            role=GroupChatParticipant.ParticipantRole.MEMBER,
            can_send_messages=True
        )
        
        # Send invitation notification
        notification_service.create_group_invite_notification(
            user_id=participant_id,
            session_id=str(group_chat.id),
            inviter_name=request.user.get_full_name() or request.user.email,
            group_name=group_chat.group_name
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Participant added successfully'
        })
        
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'User not found'
        })
    except Exception as e:
        logger.error(f"Error adding group participant: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
def discover_caregivers(request):
    """Discover available caregivers and clinicians."""
    try:
        # Get query parameters
        search_query = request.GET.get('q', '')
        role_filter = request.GET.get('role', '')
        page = int(request.GET.get('page', 1))
        per_page = int(request.GET.get('per_page', 20))
        
        # Get publicly available users
        available_users = PublicAvailability.objects.filter(
            is_publicly_available=True,
            status__in=[
                PublicAvailability.AvailabilityStatus.AVAILABLE,
                PublicAvailability.AvailabilityStatus.BUSY
            ]
        ).select_related('user')
        
        # Filter by role if specified
        if role_filter:
            available_users = available_users.filter(user__role=role_filter)
        
        # Filter by search query
        if search_query:
            available_users = available_users.filter(
                user__email__icontains=search_query
            ) | available_users.filter(
                display_name__icontains=search_query
            ) | available_users.filter(
                bio__icontains=search_query
            )
        
        # Paginate results
        paginator = Paginator(available_users, per_page)
        page_obj = paginator.get_page(page)
        
        # Format results
        users_data = []
        for availability in page_obj:
            users_data.append({
                'id': str(availability.user.id),
                'email': availability.user.email,
                'display_name': availability.display_name or availability.user.get_full_name(),
                'bio': availability.bio,
                'role': availability.user.role,
                'status': availability.status,
                'specializations': availability.specializations,
                'experience_years': availability.experience_years,
                'allow_direct_messages': availability.allow_direct_messages,
                'allow_group_invites': availability.allow_group_invites,
                'last_seen': availability.last_seen.isoformat()
            })
        
        return JsonResponse({
            'success': True,
            'users': users_data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total_pages': paginator.num_pages,
                'total_count': paginator.count,
                'has_next': page_obj.has_next(),
                'has_previous': page_obj.has_previous()
            }
        })
        
    except Exception as e:
        logger.error(f"Error discovering caregivers: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_http_methods(["POST"])
def update_public_availability(request):
    """Update user's public availability settings."""
    try:
        data = json.loads(request.body)
        
        # Get or create public availability
        availability, created = PublicAvailability.objects.get_or_create(
            user=request.user,
            defaults={
                'is_publicly_available': False,
                'status': PublicAvailability.AvailabilityStatus.OFFLINE
            }
        )
        
        # Update fields
        availability.is_publicly_available = data.get('is_publicly_available', availability.is_publicly_available)
        availability.status = data.get('status', availability.status)
        availability.display_name = data.get('display_name', availability.display_name)
        availability.bio = data.get('bio', availability.bio)
        availability.specializations = data.get('specializations', availability.specializations)
        availability.experience_years = data.get('experience_years', availability.experience_years)
        availability.allow_direct_messages = data.get('allow_direct_messages', availability.allow_direct_messages)
        availability.allow_group_invites = data.get('allow_group_invites', availability.allow_group_invites)
        availability.preferred_contact_method = data.get('preferred_contact_method', availability.preferred_contact_method)
        availability.timezone = data.get('timezone', availability.timezone)
        availability.available_hours = data.get('available_hours', availability.available_hours)
        
        availability.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Public availability updated successfully',
            'availability': {
                'is_publicly_available': availability.is_publicly_available,
                'status': availability.status,
                'display_name': availability.display_name,
                'bio': availability.bio,
                'specializations': availability.specializations,
                'experience_years': availability.experience_years,
                'allow_direct_messages': availability.allow_direct_messages,
                'allow_group_invites': availability.allow_group_invites,
                'preferred_contact_method': availability.preferred_contact_method,
                'timezone': availability.timezone,
                'available_hours': availability.available_hours
            }
        })
        
    except Exception as e:
        logger.error(f"Error updating public availability: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
def get_notifications(request):
    """Get user notifications."""
    try:
        unread_only = request.GET.get('unread_only', 'false').lower() == 'true'
        limit = int(request.GET.get('limit', 50))
        
        notifications = notification_service.get_user_notifications(
            user_id=str(request.user.id),
            limit=limit,
            unread_only=unread_only
        )
        
        return JsonResponse({
            'success': True,
            'notifications': notifications
        })
        
    except Exception as e:
        logger.error(f"Error getting notifications: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_http_methods(["POST"])
def mark_notification_read(request, notification_id):
    """Mark a notification as read."""
    try:
        success = notification_service.mark_notification_as_read(
            notification_id=notification_id,
            user_id=str(request.user.id)
        )
        
        return JsonResponse({
            'success': success,
            'message': 'Notification marked as read' if success else 'Failed to mark notification as read'
        })
        
    except Exception as e:
        logger.error(f"Error marking notification as read: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@require_http_methods(["POST"])
def dismiss_notification(request, notification_id):
    """Dismiss a notification."""
    try:
        success = notification_service.dismiss_notification(
            notification_id=notification_id,
            user_id=str(request.user.id)
        )
        
        return JsonResponse({
            'success': success,
            'message': 'Notification dismissed' if success else 'Failed to dismiss notification'
        })
        
    except Exception as e:
        logger.error(f"Error dismissing notification: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
def notification_stats(request):
    """Get notification statistics for the user."""
    try:
        stats = notification_service.get_notification_stats(
            user_id=str(request.user.id)
        )
        
        return JsonResponse({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"Error getting notification stats: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
