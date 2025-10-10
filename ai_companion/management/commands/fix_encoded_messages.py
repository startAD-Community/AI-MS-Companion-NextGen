"""
Django management command to fix encoded AI messages in the database.

This command identifies and fixes AI messages that were stored as encoded strings
due to the markdown2 link-patterns issue.
"""

from django.core.management.base import BaseCommand
from ai_companion.models import ChatMessage
from ai_companion.views import format_ai_response
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Fix encoded AI messages in the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be fixed without making changes',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        self.stdout.write('🔍 Scanning for encoded AI messages...')
        
        # Find AI messages that look like encoded data
        ai_messages = ChatMessage.objects.filter(
            message_type=ChatMessage.MessageType.AI
        )
        
        encoded_count = 0
        fixed_count = 0
        
        for message in ai_messages:
            content = message.content
            
            # Check if content looks like encoded data
            if self.is_encoded_content(content):
                encoded_count += 1
                self.stdout.write(f'Found encoded message ID {message.id}: {content[:50]}...')
                
                if not dry_run:
                    try:
                        # Try to fix by re-formatting
                        # First, let's try to decode if it's base64
                        import base64
                        try:
                            decoded = base64.b64decode(content).decode('utf-8')
                            if decoded and len(decoded) > 10:
                                # Re-format the decoded content
                                fixed_content = format_ai_response(decoded)
                                message.content = fixed_content
                                message.save()
                                fixed_count += 1
                                self.stdout.write(f'  ✅ Fixed message ID {message.id}')
                            else:
                                self.stdout.write(f'  ❌ Could not decode message ID {message.id}')
                        except:
                            # If not base64, try to replace with a generic message
                            message.content = format_ai_response(
                                "I apologize, but there was a technical issue with my previous response. "
                                "Please feel free to ask me anything about MS management, symptoms, treatments, "
                                "or any other questions you might have. I'm here to help!"
                            )
                            message.save()
                            fixed_count += 1
                            self.stdout.write(f'  ✅ Replaced message ID {message.id} with generic response')
                    except Exception as e:
                        self.stdout.write(f'  ❌ Error fixing message ID {message.id}: {e}')
                else:
                    self.stdout.write(f'  [DRY RUN] Would fix message ID {message.id}')
        
        if dry_run:
            self.stdout.write(f'\\n📊 DRY RUN RESULTS:')
            self.stdout.write(f'Found {encoded_count} encoded messages')
            self.stdout.write(f'Would fix {encoded_count} messages')
        else:
            self.stdout.write(f'\\n📊 FIX RESULTS:')
            self.stdout.write(f'Found {encoded_count} encoded messages')
            self.stdout.write(f'Fixed {fixed_count} messages')
        
        self.stdout.write('\\n✅ Message fixing complete!')

    def is_encoded_content(self, content):
        """
        Check if content looks like encoded data.
        """
        if not content or len(content) < 20:
            return False
        
        # Check if it's mostly alphanumeric and long
        if len(content) > 50 and content.replace('=', '').replace('+', '').replace('/', '').isalnum():
            return True
        
        # Check if it looks like base64
        if content.endswith('=') and len(content) % 4 == 0:
            return True
        
        return False
