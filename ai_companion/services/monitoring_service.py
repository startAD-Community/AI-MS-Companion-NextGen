"""
Monitoring Service for AI Companion

Provides comprehensive monitoring, performance metrics,
and LangSmith integration for AI system observability.
"""

import logging
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class MonitoringService:
    """
    Monitoring service for AI system observability and performance tracking.
    
    This service provides:
    - Performance metrics collection
    - LangSmith integration for tracing
    - Error tracking and alerting
    - User satisfaction monitoring
    - System health checks
    """
    
    def __init__(self):
        self.metrics_cache = {}
        self.performance_thresholds = {
            'response_time_ms': 3000,  # 3 seconds
            'error_rate': 0.05,        # 5%
            'user_satisfaction': 0.8,  # 80%
            'agent_success_rate': 0.95 # 95%
        }
        
        # LangSmith configuration
        self.langsmith_enabled = settings.LANGCHAIN_TRACING_V2 == 'true'
        self.langsmith_project = settings.LANGCHAIN_PROJECT
        
        # Performance tracking
        self.performance_metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'average_response_time': 0.0,
            'total_tokens_used': 0,
            'total_cost': 0.0
        }
    
    def start_agent_monitoring(
        self, 
        agent_name: str, 
        user_id: str, 
        session_id: str
    ) -> str:
        """
        Start monitoring an agent execution.
        
        Args:
            agent_name: Name of the agent
            user_id: User ID
            session_id: Session ID
            
        Returns:
            Monitoring session ID
        """
        try:
            monitoring_session_id = f"{agent_name}_{user_id}_{int(time.time())}"
            
            monitoring_data = {
                'agent_name': agent_name,
                'user_id': user_id,
                'session_id': session_id,
                'start_time': time.time(),
                'start_timestamp': datetime.now().isoformat(),
                'status': 'running'
            }
            
            # Store in cache
            cache_key = f"monitoring:{monitoring_session_id}"
            cache.set(cache_key, monitoring_data, 3600)  # 1 hour
            
            logger.info(f"Started monitoring for agent {agent_name}: {monitoring_session_id}")
            return monitoring_session_id
            
        except Exception as e:
            logger.error(f"Error starting agent monitoring: {e}")
            return None
    
    def end_agent_monitoring(
        self, 
        monitoring_session_id: str, 
        success: bool, 
        error_message: str = None,
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        End monitoring an agent execution.
        
        Args:
            monitoring_session_id: Monitoring session ID
            success: Whether the agent execution was successful
            error_message: Error message if failed
            metadata: Additional metadata
            
        Returns:
            Monitoring results
        """
        try:
            # Get monitoring data
            cache_key = f"monitoring:{monitoring_session_id}"
            monitoring_data = cache.get(cache_key)
            
            if not monitoring_data:
                logger.warning(f"Monitoring data not found for session: {monitoring_session_id}")
                return {}
            
            # Calculate execution time
            end_time = time.time()
            execution_time = end_time - monitoring_data['start_time']
            
            # Update monitoring data
            monitoring_data.update({
                'end_time': end_time,
                'end_timestamp': datetime.now().isoformat(),
                'execution_time_ms': execution_time * 1000,
                'success': success,
                'error_message': error_message,
                'metadata': metadata or {},
                'status': 'completed'
            })
            
            # Store updated data
            cache.set(cache_key, monitoring_data, 3600)
            
            # Update performance metrics
            self._update_performance_metrics(monitoring_data)
            
            # Log completion
            logger.info(f"Completed monitoring for session {monitoring_session_id}: {execution_time:.2f}s")
            
            return monitoring_data
            
        except Exception as e:
            logger.error(f"Error ending agent monitoring: {e}")
            return {}
    
    def _update_performance_metrics(self, monitoring_data: Dict[str, Any]) -> None:
        """Update performance metrics with monitoring data."""
        try:
            self.performance_metrics['total_requests'] += 1
            
            if monitoring_data.get('success', False):
                self.performance_metrics['successful_requests'] += 1
            else:
                self.performance_metrics['failed_requests'] += 1
            
            # Update average response time
            execution_time = monitoring_data.get('execution_time_ms', 0)
            total_requests = self.performance_metrics['total_requests']
            current_avg = self.performance_metrics['average_response_time']
            
            self.performance_metrics['average_response_time'] = (
                (current_avg * (total_requests - 1) + execution_time) / total_requests
            )
            
            # Update token usage and cost
            metadata = monitoring_data.get('metadata', {})
            if 'token_usage' in metadata:
                self.performance_metrics['total_tokens_used'] += metadata['token_usage'].get('total', 0)
            
            if 'cost' in metadata:
                self.performance_metrics['total_cost'] += metadata['cost']
            
        except Exception as e:
            logger.error(f"Error updating performance metrics: {e}")
    
    def log_agent_execution(
        self, 
        agent_name: str, 
        user_id: str, 
        session_id: str,
        input_data: Dict[str, Any],
        output_data: Dict[str, Any],
        execution_time_ms: float,
        success: bool,
        error_message: str = None
    ) -> None:
        """Log agent execution for analysis."""
        try:
            log_entry = {
                'agent_name': agent_name,
                'user_id': user_id,
                'session_id': session_id,
                'input_data': input_data,
                'output_data': output_data,
                'execution_time_ms': execution_time_ms,
                'success': success,
                'error_message': error_message,
                'timestamp': datetime.now().isoformat()
            }
            
            # In a real implementation, this would be saved to a database
            logger.info(f"Agent execution logged: {agent_name} - {execution_time_ms:.2f}ms - {'Success' if success else 'Failed'}")
            
        except Exception as e:
            logger.error(f"Error logging agent execution: {e}")
    
    def get_performance_metrics(self, days: int = 7) -> Dict[str, Any]:
        """Get performance metrics for the specified period."""
        try:
            total_requests = self.performance_metrics['total_requests']
            successful_requests = self.performance_metrics['successful_requests']
            failed_requests = self.performance_metrics['failed_requests']
            
            # Calculate rates
            success_rate = successful_requests / total_requests if total_requests > 0 else 0
            error_rate = failed_requests / total_requests if total_requests > 0 else 0
            
            return {
                'total_requests': total_requests,
                'successful_requests': successful_requests,
                'failed_requests': failed_requests,
                'success_rate': success_rate,
                'error_rate': error_rate,
                'average_response_time_ms': self.performance_metrics['average_response_time'],
                'total_tokens_used': self.performance_metrics['total_tokens_used'],
                'total_cost': self.performance_metrics['total_cost'],
                'period_days': days,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting performance metrics: {e}")
            return {}
    
    def check_system_health(self) -> Dict[str, Any]:
        """Check overall system health."""
        try:
            metrics = self.get_performance_metrics()
            
            health_status = 'healthy'
            issues = []
            
            # Check response time
            if metrics['average_response_time_ms'] > self.performance_thresholds['response_time_ms']:
                health_status = 'degraded'
                issues.append(f"High response time: {metrics['average_response_time_ms']:.2f}ms")
            
            # Check error rate
            if metrics['error_rate'] > self.performance_thresholds['error_rate']:
                health_status = 'unhealthy'
                issues.append(f"High error rate: {metrics['error_rate']:.2%}")
            
            # Check success rate
            if metrics['success_rate'] < self.performance_thresholds['agent_success_rate']:
                health_status = 'unhealthy'
                issues.append(f"Low success rate: {metrics['success_rate']:.2%}")
            
            return {
                'status': health_status,
                'issues': issues,
                'metrics': metrics,
                'thresholds': self.performance_thresholds,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error checking system health: {e}")
            return {
                'status': 'unknown',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def track_user_satisfaction(
        self, 
        user_id: str, 
        session_id: str, 
        rating: int,
        feedback: str = None
    ) -> bool:
        """Track user satisfaction rating."""
        try:
            satisfaction_data = {
                'user_id': user_id,
                'session_id': session_id,
                'rating': rating,
                'feedback': feedback,
                'timestamp': datetime.now().isoformat()
            }
            
            # Store satisfaction data
            cache_key = f"satisfaction:{user_id}:{int(time.time())}"
            cache.set(cache_key, satisfaction_data, 86400)  # 24 hours
            
            logger.info(f"User satisfaction tracked: {user_id} - {rating}/5")
            return True
            
        except Exception as e:
            logger.error(f"Error tracking user satisfaction: {e}")
            return False
    
    def get_user_satisfaction_metrics(self, days: int = 30) -> Dict[str, Any]:
        """Get user satisfaction metrics."""
        try:
            # In a real implementation, this would query the database
            # For now, return mock data
            return {
                'total_ratings': 0,
                'average_rating': 0.0,
                'rating_distribution': {
                    '5': 0,
                    '4': 0,
                    '3': 0,
                    '2': 0,
                    '1': 0
                },
                'period_days': days,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting user satisfaction metrics: {e}")
            return {}
    
    def generate_alert(self, alert_type: str, message: str, severity: str = 'warning') -> None:
        """Generate an alert for monitoring."""
        try:
            alert = {
                'type': alert_type,
                'message': message,
                'severity': severity,
                'timestamp': datetime.now().isoformat()
            }
            
            # In a real implementation, this would send to alerting system
            logger.warning(f"ALERT [{severity.upper()}]: {alert_type} - {message}")
            
        except Exception as e:
            logger.error(f"Error generating alert: {e}")
    
    def get_agent_performance(self, agent_name: str, days: int = 7) -> Dict[str, Any]:
        """Get performance metrics for a specific agent."""
        try:
            # In a real implementation, this would query the database
            return {
                'agent_name': agent_name,
                'total_executions': 0,
                'successful_executions': 0,
                'failed_executions': 0,
                'average_execution_time_ms': 0.0,
                'success_rate': 0.0,
                'period_days': days,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting agent performance: {e}")
            return {}
    
    def export_monitoring_data(self, days: int = 30) -> Dict[str, Any]:
        """Export monitoring data for analysis."""
        try:
            return {
                'performance_metrics': self.get_performance_metrics(days),
                'system_health': self.check_system_health(),
                'user_satisfaction': self.get_user_satisfaction_metrics(days),
                'export_timestamp': datetime.now().isoformat(),
                'period_days': days
            }
            
        except Exception as e:
            logger.error(f"Error exporting monitoring data: {e}")
            return {}
    
    def reset_metrics(self) -> bool:
        """Reset performance metrics."""
        try:
            self.performance_metrics = {
                'total_requests': 0,
                'successful_requests': 0,
                'failed_requests': 0,
                'average_response_time': 0.0,
                'total_tokens_used': 0,
                'total_cost': 0.0
            }
            
            logger.info("Performance metrics reset")
            return True
            
        except Exception as e:
            logger.error(f"Error resetting metrics: {e}")
            return False


# Global instance
monitoring_service = MonitoringService()
