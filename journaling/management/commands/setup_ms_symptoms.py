"""
Management command to set up MS-specific symptom categories.
"""

from django.core.management.base import BaseCommand
from journaling.models import SymptomCategory


class Command(BaseCommand):
    help = 'Set up MS-specific symptom categories'

    def handle(self, *args, **options):
        """Create comprehensive MS symptom categories."""
        
        ms_symptoms = [
            {
                'name': 'Fatigue',
                'description': 'Overwhelming tiredness that affects daily activities and doesn\'t improve with rest',
                'icon': '😴',
                'color': '#FF6B6B',
                'sort_order': 1
            },
            {
                'name': 'Cognitive Fog',
                'description': 'Memory problems, difficulty concentrating, and mental clarity issues',
                'icon': '🧠',
                'color': '#4ECDC4',
                'sort_order': 2
            },
            {
                'name': 'Mobility Issues',
                'description': 'Walking difficulties, balance problems, and coordination challenges',
                'icon': '🚶',
                'color': '#45B7D1',
                'sort_order': 3
            },
            {
                'name': 'Pain & Spasticity',
                'description': 'Muscle stiffness, spasms, and various types of pain',
                'icon': '🤕',
                'color': '#FFA07A',
                'sort_order': 4
            },
            {
                'name': 'Vision Problems',
                'description': 'Blurred vision, double vision, and eye movement difficulties',
                'icon': '👁️',
                'color': '#98D8C8',
                'sort_order': 5
            },
            {
                'name': 'Sensory Changes',
                'description': 'Numbness, tingling, burning sensations, and altered touch',
                'icon': '🤲',
                'color': '#F7DC6F',
                'sort_order': 6
            },
            {
                'name': 'Bladder & Bowel',
                'description': 'Urinary urgency, frequency, incontinence, and bowel problems',
                'icon': '🚽',
                'color': '#BB8FCE',
                'sort_order': 7
            },
            {
                'name': 'Emotional Changes',
                'description': 'Mood swings, anxiety, depression, and emotional lability',
                'icon': '😔',
                'color': '#85C1E9',
                'sort_order': 8
            },
            {
                'name': 'Sleep Disturbances',
                'description': 'Insomnia, restless sleep, and daytime sleepiness',
                'icon': '🌙',
                'color': '#D2B4DE',
                'sort_order': 9
            },
            {
                'name': 'Speech & Swallowing',
                'description': 'Slurred speech, difficulty swallowing, and voice changes',
                'icon': '🗣️',
                'color': '#F8C471',
                'sort_order': 10
            },
            {
                'name': 'Heat Sensitivity',
                'description': 'Worsening of symptoms in hot weather or during exercise',
                'icon': '🌡️',
                'color': '#EC7063',
                'sort_order': 11
            },
            {
                'name': 'Dizziness & Vertigo',
                'description': 'Feeling off-balance, spinning sensations, and lightheadedness',
                'icon': '🌀',
                'color': '#A9DFBF',
                'sort_order': 12
            }
        ]
        
        created_count = 0
        updated_count = 0
        
        for symptom_data in ms_symptoms:
            category, created = SymptomCategory.objects.get_or_create(
                name=symptom_data['name'],
                defaults={
                    'description': symptom_data['description'],
                    'icon': symptom_data['icon'],
                    'color': symptom_data['color'],
                    'sort_order': symptom_data['sort_order'],
                    'is_active': True
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created symptom category: {category.name}')
                )
            else:
                # Update existing category
                category.description = symptom_data['description']
                category.icon = symptom_data['icon']
                category.color = symptom_data['color']
                category.sort_order = symptom_data['sort_order']
                category.is_active = True
                category.save()
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'Updated symptom category: {category.name}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nSymptom categories setup complete!\n'
                f'Created: {created_count}\n'
                f'Updated: {updated_count}\n'
                f'Total: {created_count + updated_count}'
            )
        )



