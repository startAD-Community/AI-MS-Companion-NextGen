"""
Audit logging middleware for compliance and security.
"""

import json
import logging
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import get_user_model
from .audit_models import AuditLog

User = get_user_model()
audit_logger = logging.getLogger('audit')


class AuditLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to log user actions for audit compliance.
    Tracks all user interactions and system events.
    """
    
    def process_request(self, request):
        """Process incoming request and prepare audit data."""
        request._audit_data = {
            'ip_address': self._get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            'request_method': request.method,
            'request_path': request.path,
            'timestamp': None,  # Will be set in process_response
        }
    
    def process_response(self, request, response):
        """Process response and log audit information."""
        if hasattr(request, '_audit_data'):
            self._log_audit(request, response)
        return response
    
    def _get_client_ip(self, request):
        """Get the client's IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def _log_audit(self, request, response):
        """Log audit information for the request."""
        try:
            # Only log for authenticated users or important system events
            user = getattr(request, 'user', None)
            if not user or not user.is_authenticated:
                return
            
            # Determine action type based on request
            action_type = self._determine_action_type(request, response)
            if not action_type:
                return
            
            # Create audit log entry
            audit_data = {
                'user': user,
                'session_key': request.session.session_key,
                'action_type': action_type,
                'description': self._get_action_description(request, response),
                'ip_address': request._audit_data['ip_address'],
                'user_agent': request._audit_data['user_agent'],
                'request_method': request._audit_data['request_method'],
                'request_path': request._audit_data['request_path'],
                'metadata': self._get_request_metadata(request),
            }
            
            # Add severity based on response status
            if response.status_code >= 500:
                audit_data['severity'] = 'high'
            elif response.status_code >= 400:
                audit_data['severity'] = 'medium'
            else:
                audit_data['severity'] = 'low'
            
            # Create audit log entry
            AuditLog.objects.create(**audit_data)
            
        except Exception as e:
            # Log the error but don't break the request
            audit_logger.error(f"Failed to create audit log: {str(e)}")
    
    def _determine_action_type(self, request, response):
        """Determine the action type based on request and response."""
        method = request.method
        path = request.path
        
        # Authentication actions
        if 'login' in path:
            return 'login' if response.status_code == 200 else 'login'
        elif 'logout' in path:
            return 'logout'
        elif 'password' in path and method == 'POST':
            return 'password_change'
        
        # Data access actions
        if method == 'GET':
            return 'data_view'
        elif method == 'POST':
            return 'data_create'
        elif method in ['PUT', 'PATCH']:
            return 'data_update'
        elif method == 'DELETE':
            return 'data_delete'
        
        return None
    
    def _get_action_description(self, request, response):
        """Generate a human-readable description of the action."""
        method = request.method
        path = request.path
        
        if 'login' in path:
            return f"User login attempt - {path}"
        elif 'logout' in path:
            return f"User logout - {path}"
        elif 'password' in path:
            return f"Password change attempt - {path}"
        elif method == 'GET':
            return f"Data view - {path}"
        elif method == 'POST':
            return f"Data creation - {path}"
        elif method in ['PUT', 'PATCH']:
            return f"Data update - {path}"
        elif method == 'DELETE':
            return f"Data deletion - {path}"
        else:
            return f"{method} request - {path}"
    
    def _get_request_metadata(self, request):
        """Extract relevant metadata from the request."""
        metadata = {
            'status_code': None,  # Will be set in process_response
            'content_type': request.META.get('CONTENT_TYPE', ''),
            'referer': request.META.get('HTTP_REFERER', ''),
        }
        
        # Add query parameters (be careful with sensitive data)
        if request.GET:
            metadata['query_params'] = dict(request.GET)
        
        # Add request body for non-GET requests (be careful with sensitive data)
        if request.method in ['POST', 'PUT', 'PATCH']:
            try:
                if hasattr(request, 'body') and request.body:
                    # Only log non-sensitive data
                    body = request.body.decode('utf-8')
                    if len(body) < 1000:  # Only log small bodies
                        metadata['request_body'] = body
            except Exception:
                pass  # Skip if body can't be decoded
        
        return metadata



