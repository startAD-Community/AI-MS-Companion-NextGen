"""
Django management command to test authentication and role-based redirection.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import authenticate
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

User = get_user_model()


class Command(BaseCommand):
    help = 'Test authentication system and role-based redirection'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            help='Username to test with',
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Password to test with',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🚀 Starting Authentication System Tests')
        )
        self.stdout.write('=' * 60)

        # Test user authentication
        self.test_user_authentication()
        
        # Test role-based redirection
        self.test_role_redirection()
        
        # Test specific user if provided
        if options['username'] and options['password']:
            self.test_specific_user(
                options['username'], 
                options['password']
            )

    def test_user_authentication(self):
        """Test that users can be authenticated."""
        self.stdout.write('\n🔐 Testing user authentication...')
        
        test_users = [
            ('admin', 'admin123!', 'admin'),
            ('patient1', 'patient123!', 'patient'),
            ('caregiver1', 'caregiver123!', 'caregiver'),
            ('clinician1', 'clinician123!', 'clinician')
        ]
        
        for username, password, expected_role in test_users:
            user = authenticate(username=username, password=password)
            if user:
                if user.role == expected_role:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'✅ {username} ({expected_role}) authenticated successfully'
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING(
                            f'⚠️  {username} authenticated but wrong role: {user.role} (expected {expected_role})'
                        )
                    )
            else:
                self.stdout.write(
                    self.style.ERROR(
                        f'❌ {username} authentication failed'
                    )
                )

    def test_role_redirection(self):
        """Test role-based redirection using Django test client."""
        self.stdout.write('\n🔄 Testing role-based redirection...')
        
        test_users = [
            ('admin', 'admin123!', 'admin'),
            ('patient1', 'patient123!', 'patient'),
            ('caregiver1', 'caregiver123!', 'caregiver'),
            ('clinician1', 'clinician123!', 'clinician')
        ]
        
        for username, password, expected_role in test_users:
            client = Client()
            
            # Login
            login_success = client.login(username=username, password=password)
            if not login_success:
                self.stdout.write(
                    self.style.ERROR(f'❌ {username} login failed')
                )
                continue
            
            # Test home page redirection
            try:
                response = client.get('/', HTTP_HOST='127.0.0.1:8000', follow=True)
                if response.status_code == 200:
                    # Check if we're on the correct dashboard
                    current_url = response.request['PATH_INFO']
                    expected_urls = {
                        'admin': '/admin/',
                        'patient': '/patient/',
                        'caregiver': '/caregiver/',
                        'clinician': '/clinician/'
                    }
                    
                    expected_url = expected_urls.get(expected_role)
                    if expected_url and expected_url in current_url:
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'✅ {username} ({expected_role}) redirected to correct dashboard'
                            )
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(
                                f'⚠️  {username} ({expected_role}) ended up at: {current_url}'
                            )
                        )
                else:
                    self.stdout.write(
                        self.style.ERROR(
                            f'❌ {username} home page returned status {response.status_code}'
                        )
                    )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'❌ {username} exception: {e}'
                    )
                )

    def test_specific_user(self, username, password):
        """Test a specific user's authentication and redirection."""
        self.stdout.write(f'\n🎯 Testing specific user: {username}')
        
        client = Client()
        
        # Test authentication
        user = authenticate(username=username, password=password)
        if not user:
            self.stdout.write(
                self.style.ERROR(f'❌ User {username} authentication failed')
            )
            return
        
        self.stdout.write(
            self.style.SUCCESS(f'✅ User {username} authenticated successfully')
        )
        self.stdout.write(f'   Role: {user.role}')
        self.stdout.write(f'   Email: {user.email}')
        self.stdout.write(f'   Active: {user.is_active}')
        
        # Test login and redirection
        login_success = client.login(username=username, password=password)
        if login_success:
            response = client.get('/')
            if response.status_code == 302:
                self.stdout.write(f'   Redirected to: {response.url}')
            else:
                self.stdout.write(f'   Home page status: {response.status_code}')
        else:
            self.stdout.write(
                self.style.ERROR(f'❌ Client login failed for {username}')
            )
