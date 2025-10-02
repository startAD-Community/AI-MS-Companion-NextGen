"""
Django management command to create test users for each role.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from authentication.models import Profile, Consent
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    help = 'Create test users for each role with profiles and consents'

    def handle(self, *args, **options):
        # Test users data
        test_users = [
            {
                'username': 'admin',
                'email': 'admin@mscompanion.com',
                'password': 'admin123!',
                'role': 'admin',
                'first_name': 'Admin',
                'last_name': 'User'
            },
            {
                'username': 'patient1',
                'email': 'patient1@mscompanion.com',
                'password': 'patient123!',
                'role': 'patient',
                'first_name': 'Sarah',
                'last_name': 'Johnson'
            },
            {
                'username': 'patient2',
                'email': 'patient2@mscompanion.com',
                'password': 'patient123!',
                'role': 'patient',
                'first_name': 'Michael',
                'last_name': 'Chen'
            },
            {
                'username': 'caregiver1',
                'email': 'caregiver1@mscompanion.com',
                'password': 'caregiver123!',
                'role': 'caregiver',
                'first_name': 'Emma',
                'last_name': 'Wilson'
            },
            {
                'username': 'clinician1',
                'email': 'clinician1@mscompanion.com',
                'password': 'clinician123!',
                'role': 'clinician',
                'first_name': 'Dr. Robert',
                'last_name': 'Smith'
            }
        ]

        created_count = 0
        updated_count = 0

        for user_data in test_users:
            username = user_data['username']
            email = user_data['email']
            password = user_data['password']
            role = user_data['role']
            first_name = user_data['first_name']
            last_name = user_data['last_name']

            # Create or update user
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'role': role,
                    'first_name': first_name,
                    'last_name': last_name,
                    'is_active': True,
                    'is_staff': role == 'admin',
                    'is_superuser': role == 'admin',
                }
            )

            if created:
                user.set_password(password)
                user.save()
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created user: {username} ({role})')
                )
            else:
                # Update existing user
                user.email = email
                user.role = role
                user.first_name = first_name
                user.last_name = last_name
                user.is_staff = role == 'admin'
                user.is_superuser = role == 'admin'
                user.set_password(password)
                user.save()
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'Updated user: {username} ({role})')
                )

            # Create or update profile
            profile, profile_created = Profile.objects.get_or_create(
                user=user,
                defaults={
                    'language': 'en',
                    'timezone': 'UTC',
                    'notification_preferences': {
                        'email': True,
                        'push': True,
                        'sms': False
                    },
                }
            )

            if not profile_created:
                # Update existing profile
                profile.language = 'en'
                profile.timezone = 'UTC'
                profile.notification_preferences = {
                    'email': True,
                    'push': True,
                    'sms': False
                }
                profile.save()

            # Create or update consent
            consent, consent_created = Consent.objects.get_or_create(
                user=user,
                consent_type='data_processing',
                defaults={
                    'version': '1.0',
                    'consent_text': 'I consent to the processing of my personal data for MS Companion services.',
                    'consent_summary': 'Data processing consent for MS Companion',
                    'status': 'granted',
                    'granted_at': timezone.now(),
                }
            )

            if not consent_created:
                # Update existing consent
                consent.status = 'granted'
                consent.granted_at = timezone.now()
                consent.save()

        self.stdout.write(
            self.style.SUCCESS(
                f'\nSummary:\n'
                f'Created: {created_count} users\n'
                f'Updated: {updated_count} users\n'
                f'Total: {created_count + updated_count} users processed'
            )
        )

        # Display login credentials
        self.stdout.write(
            self.style.SUCCESS('\n=== LOGIN CREDENTIALS ===')
        )
        for user_data in test_users:
            self.stdout.write(
                f'{user_data["role"].upper()}: {user_data["username"]} / {user_data["password"]}'
            )
