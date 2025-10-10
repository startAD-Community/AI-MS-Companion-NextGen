"""
Alert Service for AI Companion

Handles crisis alerts, notifications, and emergency communications
to caregivers and clinicians when safety concerns are detected.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from authentication.models import User, CaregiverLink, ClinicianLink
from authentication.caregiver_models import CaregiverAlert

logger = logging.getLogger(__name__)


class AlertService:
    """
    Alert service for crisis detection and emergency notifications.
    
    This service provides:
    - Crisis alert creation and management
    - Caregiver and clinician notifications
    - Email and in-app alert delivery
    - Alert escalation protocols
    - Emergency contact coordination
    """
    
    def __init__(self):
        self.crisis_alert_types = [
            'suicidal_ideation',
            'self_harm_risk',
            'severe_depression',
            'medical_emergency',
            'safety_concern'
        ]
        
        self.alert_priorities = {
            'suicidal_ideation': 'emergency',
            'self_harm_risk': 'emergency',
            'severe_depression': 'urgent',
            'medical_emergency': 'emergency',
            'safety_concern': 'urgent'
        }
    
    def create_crisis_alert(
        self,
        user_id: str,
        alert_type: str,
        message: str,
        severity: str = 'urgent',
        additional_context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Create a crisis alert and notify all linked caregivers and clinicians.
        
        Args:
            user_id: ID of the user in crisis
            alert_type: Type of crisis alert
            message: Crisis message or description
            severity: Alert severity level
            additional_context: Additional context data
            
        Returns:
            Dict with alert creation results
        """
        try:
            # Get the user
            user = User.objects.get(id=user_id)
            
            # Create the alert
            alert = self._create_alert_record(
                user=user,
                alert_type=alert_type,
                message=message,
                severity=severity,
                additional_context=additional_context
            )
            
            # Get linked caregivers and clinicians
            caregivers = self._get_linked_caregivers(user)
            clinicians = self._get_linked_clinicians(user)
            
            # Send notifications
            notification_results = self._send_crisis_notifications(
                user=user,
                alert=alert,
                caregivers=caregivers,
                clinicians=clinicians
            )
            
            # Log the crisis event
            self._log_crisis_event(user, alert, notification_results)
            
            return {
                'success': True,
                'alert_id': str(alert.id),
                'notifications_sent': notification_results['total_sent'],
                'caregivers_notified': len(caregivers),
                'clinicians_notified': len(clinicians),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error creating crisis alert: {e}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def _create_alert_record(
        self,
        user: User,
        alert_type: str,
        message: str,
        severity: str,
        additional_context: Dict[str, Any] = None
    ) -> CaregiverAlert:
        """Create a CaregiverAlert record for the crisis."""
        
        # Map alert type to CaregiverAlert type
        alert_type_mapping = {
            'suicidal_ideation': CaregiverAlert.AlertType.EMERGENCY,
            'self_harm_risk': CaregiverAlert.AlertType.EMERGENCY,
            'severe_depression': CaregiverAlert.AlertType.MOOD_LOW,
            'medical_emergency': CaregiverAlert.AlertType.EMERGENCY,
            'safety_concern': CaregiverAlert.AlertType.KEYWORD_ALERT
        }
        
        # Map severity to CaregiverAlert severity
        severity_mapping = {
            'emergency': CaregiverAlert.SeverityLevel.EMERGENCY,
            'urgent': CaregiverAlert.SeverityLevel.URGENT,
            'warning': CaregiverAlert.SeverityLevel.WARNING,
            'info': CaregiverAlert.SeverityLevel.INFO
        }
        
        # Get or create system user for crisis alerts
        system_user = self._get_or_create_system_user()
        
        alert = CaregiverAlert.objects.create(
            alert_type=alert_type_mapping.get(alert_type, CaregiverAlert.AlertType.EMERGENCY),
            severity=severity_mapping.get(severity, CaregiverAlert.SeverityLevel.URGENT),
            title=f"Crisis Alert: {alert_type.replace('_', ' ').title()}",
            message=message,
            caregiver=system_user,  # System user as placeholder
            patient=user,
            metadata=additional_context or {}
        )
        
        return alert
    
    def _get_or_create_system_user(self) -> User:
        """Get or create a system user for crisis alerts."""
        try:
            system_user = User.objects.get(email='system@mscompanion.com')
        except User.DoesNotExist:
            system_user = User.objects.create_user(
                email='system@mscompanion.com',
                username='system_crisis_alerts',
                first_name='System',
                last_name='Crisis Alerts',
                role=User.Role.ADMIN,
                is_active=True
            )
        return system_user
    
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
    
    def _send_crisis_notifications(
        self,
        user: User,
        alert: CaregiverAlert,
        caregivers: List[User],
        clinicians: List[User]
    ) -> Dict[str, Any]:
        """Send crisis notifications to caregivers and clinicians."""
        
        notification_results = {
            'caregivers': {'sent': 0, 'failed': 0},
            'clinicians': {'sent': 0, 'failed': 0},
            'total_sent': 0
        }
        
        # Send to caregivers
        for caregiver in caregivers:
            try:
                # Create individual alert for caregiver
                caregiver_alert = CaregiverAlert.objects.create(
                    alert_type=alert.alert_type,
                    severity=alert.severity,
                    title=alert.title,
                    message=alert.message,
                    caregiver=caregiver,
                    patient=user,
                    metadata=alert.metadata
                )
                
                # Send email notification
                self._send_email_notification(caregiver, user, caregiver_alert)
                
                notification_results['caregivers']['sent'] += 1
                notification_results['total_sent'] += 1
                
            except Exception as e:
                logger.error(f"Error sending caregiver notification: {e}")
                notification_results['caregivers']['failed'] += 1
        
        # Send to clinicians
        for clinician in clinicians:
            try:
                # Create individual alert for clinician
                clinician_alert = CaregiverAlert.objects.create(
                    alert_type=alert.alert_type,
                    severity=alert.severity,
                    title=alert.title,
                    message=alert.message,
                    caregiver=clinician,  # Using caregiver field for clinicians too
                    patient=user,
                    metadata=alert.metadata
                )
                
                # Send email notification
                self._send_email_notification(clinician, user, clinician_alert)
                
                notification_results['clinicians']['sent'] += 1
                notification_results['total_sent'] += 1
                
            except Exception as e:
                logger.error(f"Error sending clinician notification: {e}")
                notification_results['clinicians']['failed'] += 1
        
        return notification_results
    
    def _send_email_notification(
        self,
        recipient: User,
        patient: User,
        alert: CaregiverAlert
    ) -> bool:
        """Send email notification for crisis alert."""
        try:
            # Prepare email context
            context = {
                'recipient_name': recipient.get_full_name() or recipient.email,
                'patient_name': patient.get_full_name() or patient.email,
                'alert_title': alert.title,
                'alert_message': alert.message,
                'alert_severity': alert.get_severity_display(),
                'alert_type': alert.get_alert_type_display(),
                'timestamp': alert.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'site_url': getattr(settings, 'SITE_URL', 'https://mscompanion.com'),
                'is_emergency': alert.severity == CaregiverAlert.SeverityLevel.EMERGENCY
            }
            
            # Render email templates
            subject = f"🚨 CRISIS ALERT: {patient.get_full_name() or patient.email}"
            if alert.severity == CaregiverAlert.SeverityLevel.EMERGENCY:
                subject = f"🚨 EMERGENCY ALERT: {patient.get_full_name() or patient.email}"
            
            html_message = render_to_string('emails/crisis_alert.html', context)
            plain_message = render_to_string('emails/crisis_alert.txt', context)
            
            # Send email
            send_mail(
                subject=subject,
                message=plain_message,
                html_message=html_message,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@mscompanion.com'),
                recipient_list=[recipient.email],
                fail_silently=False
            )
            
            logger.info(f"Crisis alert email sent to {recipient.email}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending email notification: {e}")
            return False
    
    def _log_crisis_event(
        self,
        user: User,
        alert: CaregiverAlert,
        notification_results: Dict[str, Any]
    ) -> None:
        """Log crisis event for audit purposes."""
        try:
            crisis_log = {
                'user_id': str(user.id),
                'user_email': user.email,
                'alert_id': str(alert.id),
                'alert_type': alert.alert_type,
                'severity': alert.severity,
                'notifications_sent': notification_results['total_sent'],
                'caregivers_notified': notification_results['caregivers']['sent'],
                'clinicians_notified': notification_results['clinicians']['sent'],
                'timestamp': datetime.now().isoformat()
            }
            
            logger.warning(f"CRISIS EVENT LOGGED: {crisis_log}")
            
        except Exception as e:
            logger.error(f"Error logging crisis event: {e}")
    
    def get_active_crisis_alerts(self, user_id: str) -> List[Dict[str, Any]]:
        """Get active crisis alerts for a user."""
        try:
            alerts = CaregiverAlert.objects.filter(
                patient_id=user_id,
                severity__in=[
                    CaregiverAlert.SeverityLevel.EMERGENCY,
                    CaregiverAlert.SeverityLevel.URGENT
                ],
                acknowledged=False
            ).order_by('-created_at')
            
            return [
                {
                    'id': str(alert.id),
                    'title': alert.title,
                    'message': alert.message,
                    'severity': alert.severity,
                    'alert_type': alert.alert_type,
                    'created_at': alert.created_at.isoformat(),
                    'acknowledged': alert.acknowledged
                }
                for alert in alerts
            ]
            
        except Exception as e:
            logger.error(f"Error getting active crisis alerts: {e}")
            return []
    
    def acknowledge_crisis_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """Acknowledge a crisis alert."""
        try:
            alert = CaregiverAlert.objects.get(id=alert_id)
            alert.acknowledge()
            alert.acknowledged_by = acknowledged_by
            alert.save()
            
            logger.info(f"Crisis alert {alert_id} acknowledged by {acknowledged_by}")
            return True
            
        except CaregiverAlert.DoesNotExist:
            logger.error(f"Crisis alert {alert_id} not found")
            return False
        except Exception as e:
            logger.error(f"Error acknowledging crisis alert: {e}")
            return False
    
    def get_crisis_statistics(self, days: int = 30) -> Dict[str, Any]:
        """Get crisis alert statistics."""
        try:
            since_date = datetime.now() - timedelta(days=days)
            
            alerts = CaregiverAlert.objects.filter(
                created_at__gte=since_date,
                alert_type=CaregiverAlert.AlertType.EMERGENCY
            )
            
            return {
                'total_alerts': alerts.count(),
                'emergency_alerts': alerts.filter(severity=CaregiverAlert.SeverityLevel.EMERGENCY).count(),
                'urgent_alerts': alerts.filter(severity=CaregiverAlert.SeverityLevel.URGENT).count(),
                'acknowledged_alerts': alerts.filter(acknowledged=True).count(),
                'pending_alerts': alerts.filter(acknowledged=False).count(),
                'period_days': days,
                'average_response_time': self._calculate_average_response_time(alerts)
            }
            
        except Exception as e:
            logger.error(f"Error getting crisis statistics: {e}")
            return {}
    
    def _calculate_average_response_time(self, alerts) -> Optional[float]:
        """Calculate average response time for acknowledged alerts."""
        try:
            acknowledged_alerts = alerts.filter(
                acknowledged=True,
                acknowledged_at__isnull=False
            )
            
            if not acknowledged_alerts.exists():
                return None
            
            total_time = 0
            count = 0
            
            for alert in acknowledged_alerts:
                if alert.acknowledged_at:
                    response_time = (alert.acknowledged_at - alert.created_at).total_seconds()
                    total_time += response_time
                    count += 1
            
            return total_time / count if count > 0 else None
            
        except Exception as e:
            logger.error(f"Error calculating average response time: {e}")
            return None


# Global instance
alert_service = AlertService()
