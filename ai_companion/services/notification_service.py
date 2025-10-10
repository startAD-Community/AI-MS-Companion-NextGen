"""
Notification Service for AI Companion

Handles push notifications, in-app alerts, and real-time notifications
for crisis alerts, group chat messages, and system updates.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from django.db import transaction
from django.core.cache import cache

from ai_companion.models import PushNotification, PublicAvailability
from authentication.models import User, CaregiverLink, ClinicianLink

logger = logging.getLogger(__name__)


class NotificationService:
    """
    Service for managing push notifications and in-app alerts.
    
    This service provides:
    - Crisis alert notifications
    - Group chat notifications
    - System notifications
    - Real-time notification delivery
    - Notification management and cleanup
    """
    
    def __init__(self):
        self.notification_types = {
            'crisis_alert': PushNotification.NotificationType.CRISIS_ALERT,
            'message_received': PushNotification.NotificationType.MESSAGE_RECEIVED,
            'group_invite': PushNotification.NotificationType.GROUP_INVITE,
            'appointment_reminder': PushNotification.NotificationType.APPOINTMENT_REMINDER,
            'medication_reminder': PushNotification.NotificationType.MEDICATION_REMINDER,
            'system_update': PushNotification.NotificationType.SYSTEM_UPDATE,
            'general': PushNotification.NotificationType.GENERAL
        }
        
        self.priorities = {
            'low': PushNotification.Priority.LOW,
            'normal': PushNotification.Priority.NORMAL,
            'high': PushNotification.Priority.HIGH,
            'urgent': PushNotification.Priority.URGENT,
            'critical': PushNotification.Priority.CRITICAL
        }
    
    def create_crisis_notification(
        self,
        user_id: str,
        crisis_details: Dict[str, Any],
        related_session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a crisis alert notification for caregivers and clinicians.
        
        Args:
            user_id: ID of the user in crisis
            crisis_details: Crisis information and context
            related_session_id: Related chat session ID
            
        Returns:
            Dict with notification creation results
        """
        try:
            user = User.objects.get(id=user_id)
            
            # Get linked caregivers and clinicians
            caregivers = self._get_linked_caregivers(user)
            clinicians = self._get_linked_clinicians(user)
            
            # Create notifications for each linked user
            notification_results = {
                'caregivers': {'created': 0, 'failed': 0},
                'clinicians': {'created': 0, 'failed': 0},
                'total_created': 0
            }
            
            # Create crisis notifications
            for caregiver in caregivers:
                try:
                    self._create_crisis_notification_for_user(
                        user=caregiver,
                        patient=user,
                        crisis_details=crisis_details,
                        related_session_id=related_session_id
                    )
                    notification_results['caregivers']['created'] += 1
                    notification_results['total_created'] += 1
                except Exception as e:
                    logger.error(f"Error creating crisis notification for caregiver {caregiver.id}: {e}")
                    notification_results['caregivers']['failed'] += 1
            
            for clinician in clinicians:
                try:
                    self._create_crisis_notification_for_user(
                        user=clinician,
                        patient=user,
                        crisis_details=crisis_details,
                        related_session_id=related_session_id
                    )
                    notification_results['clinicians']['created'] += 1
                    notification_results['total_created'] += 1
                except Exception as e:
                    logger.error(f"Error creating crisis notification for clinician {clinician.id}: {e}")
                    notification_results['clinicians']['failed'] += 1
            
            # Log the crisis notification event
            self._log_crisis_notification(user, crisis_details, notification_results)
            
            return {
                'success': True,
                'notifications_created': notification_results['total_created'],
                'caregivers_notified': notification_results['caregivers']['created'],
                'clinicians_notified': notification_results['clinicians']['created'],
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error creating crisis notifications: {e}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def _create_crisis_notification_for_user(
        self,
        user: User,
        patient: User,
        crisis_details: Dict[str, Any],
        related_session_id: Optional[str] = None
    ) -> PushNotification:
        """Create a crisis notification for a specific user."""
        
        # Get related session if provided
        related_session = None
        if related_session_id:
            try:
                from ai_companion.models import ChatSession
                related_session = ChatSession.objects.get(id=related_session_id)
            except ChatSession.DoesNotExist:
                pass
        
        # Create notification
        notification = PushNotification.objects.create(
            user=user,
            notification_type=PushNotification.NotificationType.CRISIS_ALERT,
            priority=PushNotification.Priority.CRITICAL,
            title=f"🚨 Crisis Alert: {patient.get_full_name() or patient.email}",
            message=self._format_crisis_message(patient, crisis_details),
            related_session=related_session,
            action_url=f"/caregiver/patient/{patient.id}/",
            action_text="View Patient",
            metadata={
                'patient_id': str(patient.id),
                'patient_email': patient.email,
                'crisis_type': crisis_details.get('alert_type', 'unknown'),
                'risk_level': crisis_details.get('risk_level', 'unknown'),
                'indicators': crisis_details.get('indicators', []),
                'timestamp': datetime.now().isoformat()
            }
        )
        
        return notification
    
    def _format_crisis_message(self, patient: User, crisis_details: Dict[str, Any]) -> str:
        """Format crisis message for notification."""
        risk_level = crisis_details.get('risk_level', 'unknown')
        alert_type = crisis_details.get('alert_type', 'safety concern')
        
        message_parts = [
            f"🚨 CRISIS ALERT - Risk Level: {risk_level.upper()}",
            "",
            f"Patient: {patient.get_full_name() or patient.email}",
            f"Alert Type: {alert_type.replace('_', ' ').title()}",
            "",
            "IMMEDIATE ACTION REQUIRED:",
            "- Contact the patient immediately",
            "- Provide emotional support and reassurance",
            "- Consider professional intervention if needed",
            "- Monitor for additional crisis indicators",
            "",
            "Emergency Resources:",
            "- National Suicide Prevention Lifeline: 988",
            "- Crisis Text Line: Text HOME to 741741",
            "- Emergency Services: 911"
        ]
        
        return "\n".join(message_parts)
    
    def create_group_chat_notification(
        self,
        user_id: str,
        session_id: str,
        message_preview: str,
        sender_name: str
    ) -> bool:
        """
        Create a notification for a new group chat message.
        
        Args:
            user_id: ID of user to notify
            session_id: Chat session ID
            message_preview: Preview of the message
            sender_name: Name of the sender
            
        Returns:
            True if successful, False otherwise
        """
        try:
            user = User.objects.get(id=user_id)
            
            # Get the chat session
            from ai_companion.models import ChatSession
            session = ChatSession.objects.get(id=session_id)
            
            # Create notification
            PushNotification.objects.create(
                user=user,
                notification_type=PushNotification.NotificationType.MESSAGE_RECEIVED,
                priority=PushNotification.Priority.NORMAL,
                title=f"New message in {session.group_name or 'Group Chat'}",
                message=f"{sender_name}: {message_preview[:100]}{'...' if len(message_preview) > 100 else ''}",
                related_session=session,
                action_url=f"/ai-companion/chat/{session.id}/",
                action_text="View Chat",
                metadata={
                    'session_id': str(session.id),
                    'sender_name': sender_name,
                    'message_preview': message_preview,
                    'timestamp': datetime.now().isoformat()
                }
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error creating group chat notification: {e}")
            return False
    
    def create_group_invite_notification(
        self,
        user_id: str,
        session_id: str,
        inviter_name: str,
        group_name: str
    ) -> bool:
        """
        Create a notification for a group chat invitation.
        
        Args:
            user_id: ID of user to invite
            session_id: Chat session ID
            inviter_name: Name of the person sending the invite
            group_name: Name of the group
            
        Returns:
            True if successful, False otherwise
        """
        try:
            user = User.objects.get(id=user_id)
            
            # Get the chat session
            from ai_companion.models import ChatSession
            session = ChatSession.objects.get(id=session_id)
            
            # Create notification
            PushNotification.objects.create(
                user=user,
                notification_type=PushNotification.NotificationType.GROUP_INVITE,
                priority=PushNotification.Priority.NORMAL,
                title=f"Group Chat Invitation",
                message=f"{inviter_name} invited you to join '{group_name}'",
                related_session=session,
                action_url=f"/ai-companion/chat/{session.id}/",
                action_text="Join Group",
                metadata={
                    'session_id': str(session.id),
                    'inviter_name': inviter_name,
                    'group_name': group_name,
                    'timestamp': datetime.now().isoformat()
                }
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error creating group invite notification: {e}")
            return False
    
    def get_user_notifications(
        self,
        user_id: str,
        limit: int = 50,
        unread_only: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Get notifications for a user.
        
        Args:
            user_id: User ID
            limit: Maximum number of notifications to return
            unread_only: Whether to return only unread notifications
            
        Returns:
            List of notification dictionaries
        """
        try:
            user = User.objects.get(id=user_id)
            
            # Build query
            notifications_query = PushNotification.objects.filter(user=user)
            
            if unread_only:
                notifications_query = notifications_query.filter(is_read=False)
            
            # Get notifications
            notifications = notifications_query.order_by('-created_at')[:limit]
            
            # Format for JSON response
            formatted_notifications = []
            for notification in notifications:
                formatted_notifications.append({
                    'id': str(notification.id),
                    'type': notification.notification_type,
                    'priority': notification.priority,
                    'title': notification.title,
                    'message': notification.message,
                    'is_read': notification.is_read,
                    'read_at': notification.read_at.isoformat() if notification.read_at else None,
                    'is_dismissed': notification.is_dismissed,
                    'dismissed_at': notification.dismissed_at.isoformat() if notification.dismissed_at else None,
                    'action_url': notification.action_url,
                    'action_text': notification.action_text,
                    'created_at': notification.created_at.isoformat(),
                    'metadata': notification.metadata or {}
                })
            
            return formatted_notifications
            
        except Exception as e:
            logger.error(f"Error getting user notifications: {e}")
            return []
    
    def mark_notification_as_read(self, notification_id: str, user_id: str) -> bool:
        """
        Mark a notification as read.
        
        Args:
            notification_id: Notification ID
            user_id: User ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            notification = PushNotification.objects.get(
                id=notification_id,
                user_id=user_id
            )
            notification.mark_as_read()
            return True
            
        except PushNotification.DoesNotExist:
            logger.error(f"Notification {notification_id} not found for user {user_id}")
            return False
        except Exception as e:
            logger.error(f"Error marking notification as read: {e}")
            return False
    
    def dismiss_notification(self, notification_id: str, user_id: str) -> bool:
        """
        Dismiss a notification.
        
        Args:
            notification_id: Notification ID
            user_id: User ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            notification = PushNotification.objects.get(
                id=notification_id,
                user_id=user_id
            )
            notification.dismiss()
            return True
            
        except PushNotification.DoesNotExist:
            logger.error(f"Notification {notification_id} not found for user {user_id}")
            return False
        except Exception as e:
            logger.error(f"Error dismissing notification: {e}")
            return False
    
    def get_notification_stats(self, user_id: str) -> Dict[str, Any]:
        """
        Get notification statistics for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Dict with notification statistics
        """
        try:
            user = User.objects.get(id=user_id)
            
            notifications = PushNotification.objects.filter(user=user)
            
            return {
                'total_notifications': notifications.count(),
                'unread_count': notifications.filter(is_read=False).count(),
                'dismissed_count': notifications.filter(is_dismissed=True).count(),
                'crisis_alerts': notifications.filter(
                    notification_type=PushNotification.NotificationType.CRISIS_ALERT
                ).count(),
                'unread_crisis_alerts': notifications.filter(
                    notification_type=PushNotification.NotificationType.CRISIS_ALERT,
                    is_read=False
                ).count()
            }
            
        except Exception as e:
            logger.error(f"Error getting notification stats: {e}")
            return {}
    
    def cleanup_old_notifications(self, days: int = 30) -> int:
        """
        Clean up old notifications.
        
        Args:
            days: Number of days to keep notifications
            
        Returns:
            Number of notifications deleted
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # Delete old dismissed notifications
            deleted_count = PushNotification.objects.filter(
                is_dismissed=True,
                dismissed_at__lt=cutoff_date
            ).delete()[0]
            
            logger.info(f"Cleaned up {deleted_count} old notifications")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up old notifications: {e}")
            return 0
    
    def _get_linked_caregivers(self, user: User) -> List[User]:
        """Get all active caregivers linked to the user."""
        try:
            caregiver_links = CaregiverLink.objects.filter(
                patient=user,
                status=CaregiverLink.LinkStatus.ACTIVE,
                can_receive_notifications=True
            ).select_related('caregiver')
            
            return [link.caregiver for link in caregiver_links]
        except Exception as e:
            logger.error(f"Error getting linked caregivers: {e}")
            return []
    
    def _get_linked_clinicians(self, user: User) -> List[User]:
        """Get all active clinicians linked to the user."""
        try:
            clinician_links = ClinicianLink.objects.filter(
                patient=user,
                status=ClinicianLink.LinkStatus.ACTIVE,
                can_receive_notifications=True
            ).select_related('clinician')
            
            return [link.clinician for link in clinician_links]
        except Exception as e:
            logger.error(f"Error getting linked clinicians: {e}")
            return []
    
    def _log_crisis_notification(
        self,
        user: User,
        crisis_details: Dict[str, Any],
        notification_results: Dict[str, Any]
    ) -> None:
        """Log crisis notification event for audit purposes."""
        try:
            crisis_log = {
                'user_id': str(user.id),
                'user_email': user.email,
                'crisis_type': crisis_details.get('alert_type', 'unknown'),
                'risk_level': crisis_details.get('risk_level', 'unknown'),
                'notifications_created': notification_results['total_created'],
                'caregivers_notified': notification_results['caregivers']['created'],
                'clinicians_notified': notification_results['clinicians']['created'],
                'timestamp': datetime.now().isoformat()
            }
            
            logger.warning(f"CRISIS NOTIFICATION LOGGED: {crisis_log}")
            
        except Exception as e:
            logger.error(f"Error logging crisis notification: {e}")


# Global instance
notification_service = NotificationService()
