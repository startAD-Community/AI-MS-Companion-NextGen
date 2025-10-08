"""
Management command to set up test consents for patients.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from authentication.models import Consent

User = get_user_model()


class Command(BaseCommand):
    help = 'Set up test consents for patients'

    def handle(self, *args, **options):
        # Get all patients
        patients = User.objects.filter(role='patient')
        
        created_count = 0
        for patient in patients:
            # Create caregiver access consent if it doesn't exist
            consent, created = Consent.objects.get_or_create(
                user=patient,
                consent_type='caregiver_access',
                defaults={
                    'status': 'granted',
                    'version': '1.0',
                    'consent_text': 'I consent to having a caregiver access my health data and communicate with me.',
                    'consent_summary': 'Caregiver access consent for health data sharing and communication.',
                    'granted_at': None  # Will be set when status is granted
                }
            )
            
            if created:
                consent.granted_at = consent.created_at
                consent.save()
                created_count += 1
                self.stdout.write(f'Created caregiver consent for {patient.email}')
            else:
                self.stdout.write(f'Caregiver consent already exists for {patient.email}')
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully processed {patients.count()} patients. Created {created_count} new consents.')
        )
