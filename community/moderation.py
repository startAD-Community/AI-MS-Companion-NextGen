"""
Content moderation service for Community Forum.
"""

import re
from typing import Dict, List, Tuple
from .models import ContentModeration, ForumPost, ForumReply


class ContentModerationService:
    """
    Service for analyzing and moderating forum content.
    """
    
    # Basic keyword-based filtering (can be enhanced with AI)
    TOXIC_KEYWORDS = [
        'hate', 'stupid', 'idiot', 'dumb', 'ugly', 'fat', 'loser',
        'kill', 'die', 'suicide', 'self-harm', 'cut', 'hurt'
    ]
    
    SPAM_PATTERNS = [
        r'https?://[^\s]+',  # URLs
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email addresses
        r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',  # Phone numbers
    ]
    
    def analyze_content(self, text: str) -> Dict:
        """
        Analyze content for toxicity and inappropriate content.
        Returns analysis results with scores and categories.
        """
        if not text or not text.strip():
            return {
                'is_safe': True,
                'toxicity_score': 0.0,
                'categories': [],
                'reasons': []
            }
        
        text_lower = text.lower()
        reasons = []
        categories = []
        toxicity_score = 0.0
        
        # Check for toxic keywords
        toxic_matches = [word for word in self.TOXIC_KEYWORDS if word in text_lower]
        if toxic_matches:
            toxicity_score += 0.3
            categories.append('toxic_language')
            reasons.append(f"Contains potentially toxic words: {', '.join(toxic_matches)}")
        
        # Check for spam patterns
        spam_matches = []
        for pattern in self.SPAM_PATTERNS:
            matches = re.findall(pattern, text)
            if matches:
                spam_matches.extend(matches)
        
        if spam_matches:
            toxicity_score += 0.4
            categories.append('spam')
            reasons.append(f"Contains spam patterns: {', '.join(spam_matches[:3])}")
        
        # Check for excessive caps (shouting)
        caps_ratio = sum(1 for c in text if c.isupper()) / len(text) if text else 0
        if caps_ratio > 0.7:
            toxicity_score += 0.1
            categories.append('excessive_caps')
            reasons.append("Contains excessive capitalization")
        
        # Check for repetitive characters
        if re.search(r'(.)\1{4,}', text):
            toxicity_score += 0.2
            categories.append('repetitive')
            reasons.append("Contains repetitive characters")
        
        # Check for very short content (potential spam)
        if len(text.strip()) < 10:
            toxicity_score += 0.1
            categories.append('too_short')
            reasons.append("Content is very short")
        
        # Check for very long content (potential spam)
        if len(text) > 5000:
            toxicity_score += 0.1
            categories.append('too_long')
            reasons.append("Content is very long")
        
        # Normalize score to 0-1 range
        toxicity_score = min(toxicity_score, 1.0)
        
        return {
            'is_safe': toxicity_score < 0.3,
            'toxicity_score': toxicity_score,
            'categories': categories,
            'reasons': reasons
        }
    
    def should_auto_approve(self, score: float) -> bool:
        """
        Determine if content should be auto-approved.
        """
        return score < 0.3
    
    def should_auto_flag(self, score: float) -> bool:
        """
        Determine if content should be flagged for review.
        """
        return score > 0.7
    
    def should_hold_for_review(self, score: float) -> bool:
        """
        Determine if content should be held for manual review.
        """
        return score > 0.7
    
    def moderate_content(self, content_type: str, content_id: str, text: str, flagged_by=None) -> ContentModeration:
        """
        Moderate content and create moderation record.
        """
        analysis = self.analyze_content(text)
        
        # Determine moderation status
        if self.should_hold_for_review(analysis['toxicity_score']):
            status = 'pending_review'
        elif self.should_auto_flag(analysis['toxicity_score']):
            status = 'pending_review'
        else:
            status = 'approved'
        
        # Create moderation record
        moderation = ContentModeration.objects.create(
            content_type=content_type,
            content_id=content_id,
            flagged_by=flagged_by,
            ai_score=analysis['toxicity_score'],
            ai_categories=analysis['categories'],
            status=status
        )
        
        return moderation
    
    def moderate_post(self, post: ForumPost, flagged_by=None) -> ContentModeration:
        """
        Moderate a forum post.
        """
        # Analyze title and content
        title_score = self.analyze_content(post.title or '')
        content_score = self.analyze_content(post.content)
        
        # Use the higher score
        max_score = max(title_score['toxicity_score'], content_score['toxicity_score'])
        all_categories = list(set(title_score['categories'] + content_score['categories']))
        
        # Create analysis result
        analysis = {
            'is_safe': max_score < 0.3,
            'toxicity_score': max_score,
            'categories': all_categories,
            'reasons': title_score['reasons'] + content_score['reasons']
        }
        
        # Determine moderation status
        if self.should_hold_for_review(max_score):
            status = 'pending_review'
        elif self.should_auto_flag(max_score):
            status = 'pending_review'
        else:
            status = 'approved'
        
        # Create moderation record
        moderation = ContentModeration.objects.create(
            content_type='post',
            content_id=str(post.id),
            flagged_by=flagged_by,
            ai_score=max_score,
            ai_categories=all_categories,
            status=status
        )
        
        # Update post moderation status
        post.moderation_status = status
        post.is_moderated = True
        post.save(update_fields=['moderation_status', 'is_moderated'])
        
        return moderation
    
    def moderate_reply(self, reply: ForumReply, flagged_by=None) -> ContentModeration:
        """
        Moderate a forum reply.
        """
        analysis = self.analyze_content(reply.content)
        
        # Determine moderation status
        if self.should_hold_for_review(analysis['toxicity_score']):
            status = 'pending_review'
        elif self.should_auto_flag(analysis['toxicity_score']):
            status = 'pending_review'
        else:
            status = 'approved'
        
        # Create moderation record
        moderation = ContentModeration.objects.create(
            content_type='reply',
            content_id=str(reply.id),
            flagged_by=flagged_by,
            ai_score=analysis['toxicity_score'],
            ai_categories=analysis['categories'],
            status=status
        )
        
        # Update reply moderation status
        reply.moderation_status = status
        reply.is_moderated = True
        reply.save(update_fields=['moderation_status', 'is_moderated'])
        
        return moderation
    
    def get_moderation_queue(self, status='pending_review'):
        """
        Get content pending moderation review.
        """
        return ContentModeration.objects.filter(
            status=status
        ).order_by('-created_at')
    
    def approve_content(self, moderation: ContentModeration, reviewed_by, notes=''):
        """
        Approve moderated content.
        """
        moderation.status = 'approved'
        moderation.reviewed_by = reviewed_by
        moderation.review_notes = notes
        moderation.save()
        
        # Update the actual content
        if moderation.content_type == 'post':
            try:
                post = ForumPost.objects.get(id=moderation.content_id)
                post.moderation_status = 'approved'
                post.moderated_by = reviewed_by
                post.moderated_at = timezone.now()
                post.save()
            except ForumPost.DoesNotExist:
                pass
        elif moderation.content_type == 'reply':
            try:
                reply = ForumReply.objects.get(id=moderation.content_id)
                reply.moderation_status = 'approved'
                reply.save()
            except ForumReply.DoesNotExist:
                pass
    
    def remove_content(self, moderation: ContentModeration, reviewed_by, notes=''):
        """
        Remove moderated content.
        """
        moderation.status = 'removed'
        moderation.reviewed_by = reviewed_by
        moderation.review_notes = notes
        moderation.save()
        
        # Update the actual content
        if moderation.content_type == 'post':
            try:
                post = ForumPost.objects.get(id=moderation.content_id)
                post.moderation_status = 'removed'
                post.moderated_by = reviewed_by
                post.moderated_at = timezone.now()
                post.save()
            except ForumPost.DoesNotExist:
                pass
        elif moderation.content_type == 'reply':
            try:
                reply = ForumReply.objects.get(id=moderation.content_id)
                reply.moderation_status = 'removed'
                reply.save()
            except ForumReply.DoesNotExist:
                pass


# Global instance
moderation_service = ContentModerationService()
