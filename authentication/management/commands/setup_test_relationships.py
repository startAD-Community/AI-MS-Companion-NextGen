"""
Management command to set up test relationships between patients, caregivers, and clinicians.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from authentication.models import CaregiverLink, ClinicianLink

User = get_user_model()


class Command(BaseCommand):
    help = 'Set up test relationships between patients, caregivers, and clinicians'

    def handle(self, *args, **options):
        # Get users by role
        patients = User.objects.filter(role='patient')
        caregivers = User.objects.filter(role='caregiver')
        clinicians = User.objects.filter(role='clinician')
        
        created_links = 0
        
        # Create caregiver links
        if patients.exists() and caregivers.exists():
            for i, patient in enumerate(patients):
                caregiver = caregivers[i % caregivers.count()]  # Cycle through caregivers
                
                # Create active caregiver link
                link, created = CaregiverLink.objects.get_or_create(
                    patient=patient,
                    caregiver=caregiver,
                    defaults={
                        'status': 'active',
                        'relationship': 'family member',
                        'can_view_journals': True,
                        'can_view_ai_chats': False,
                        'can_receive_notifications': True,
                        'approved_at': None,
                        'caregiver_approved_at': None,
                        'patient_confirmed_at': None
                    }
                )
                
                if created:
                    created_links += 1
                    self.stdout.write(f'Created caregiver link: {caregiver.email} -> {patient.email}')
                else:
                    self.stdout.write(f'Caregiver link already exists: {caregiver.email} -> {patient.email}')
        
        # Create clinician links
        if patients.exists() and clinicians.exists():
            for i, patient in enumerate(patients):
                clinician = clinicians[i % clinicians.count()]  # Cycle through clinicians
                
                # Create active clinician link
                link, created = ClinicianLink.objects.get_or_create(
                    patient=patient,
                    clinician=clinician,
                    defaults={
                        'status': 'active',
                        'relationship': 'doctor',
                        'can_view_journals': True,
                        'can_view_ai_chats': False,
                        'can_receive_notifications': True,
                        'can_prescribe_medications': True,
                        'can_view_medical_history': True,
                        'approved_at': None,
                        'clinician_approved_at': None,
                        'patient_confirmed_at': None
                    }
                )
                
                if created:
                    created_links += 1
                    self.stdout.write(f'Created clinician link: {clinician.email} -> {patient.email}')
                else:
                    self.stdout.write(f'Clinician link already exists: {clinician.email} -> {patient.email}')
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_links} new relationships.')
        )
