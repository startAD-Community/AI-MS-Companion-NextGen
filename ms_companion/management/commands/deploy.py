from django.core.management.base import BaseCommand
from django.core.management import call_command

class Command(BaseCommand):
    help = 'Performs all necessary deployment steps: migrate, collectstatic, and setup initial data.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting deployment steps...'))

        # Apply database migrations
        self.stdout.write(self.style.SUCCESS('Applying database migrations...'))
        call_command('migrate')
        self.stdout.write(self.style.SUCCESS('Database migrations applied successfully.'))

        # Collect static files
        self.stdout.write(self.style.SUCCESS('Collecting static files...'))
        call_command('collectstatic', '--noinput')
        self.stdout.write(self.style.SUCCESS('Static files collected successfully.'))

        # Setup initial data
        self.stdout.write(self.style.SUCCESS('Setting up initial data...'))
        
        # Create test users
        try:
            call_command('create_test_users')
            self.stdout.write(self.style.SUCCESS('Test users created successfully.'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Test users creation failed: {e}'))

        # Setup MS symptoms
        try:
            call_command('setup_ms_symptoms')
            self.stdout.write(self.style.SUCCESS('MS symptoms setup completed successfully.'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'MS symptoms setup failed: {e}'))

        # Create test symptom entries
        try:
            call_command('create_test_symptom_entries')
            self.stdout.write(self.style.SUCCESS('Test symptom entries created successfully.'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Test symptom entries creation failed: {e}'))

        self.stdout.write(self.style.SUCCESS('Deployment steps completed successfully.'))



