"""
Community Forum Models

Implements forum spaces, posts, replies, friend connections,
notifications, and moderation for MS Companion community features.
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from data_security.models import EncryptedTextField, EncryptedCharField
import uuid

User = get_user_model()


class ForumSpace(models.Model):
    """
    Forum spaces/categories where users can create posts.
    Examples: Daily Motivation, Treatment Experiences, Lifestyle Tips
    """
    
    class SpaceType(models.TextChoices):
        GENERAL = 'general', 'General Discussion'
        SUPPORT = 'support', 'Support & Motivation'
        TREATMENT = 'treatment', 'Treatment & Medications'
        LIFESTYLE = 'lifestyle', 'Lifestyle & Wellness'
        FUN = 'fun', 'Fun & Humor'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Space details
    name = models.CharField(max_length=100, help_text="Space name (e.g., Daily Motivation)")
    description = models.TextField(help_text="Space description")
    space_type = models.CharField(
        max_length=20,
        choices=SpaceType.choices,
        default=SpaceType.GENERAL
    )
    icon = models.CharField(
        max_length=10,
        default='💬',
        help_text="Emoji or icon for the space"
    )
    
    # Creator and status
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_spaces'
    )
    is_active = models.BooleanField(default=True)
    
    # Cached counts for performance
    member_count = models.PositiveIntegerField(default=0)
    post_count = models.PositiveIntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'forum_space'
        verbose_name = 'Forum Space'
        verbose_name_plural = 'Forum Spaces'
        indexes = [
            models.Index(fields=['space_type', 'is_active']),
            models.Index(fields=['name']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_space_type_display()})"


class ForumPost(models.Model):
    """
    Main forum posts created by users in spaces.
    Supports text, image, audio, and shared journal entries.
    """
    
    class PostType(models.TextChoices):
        TEXT = 'text', 'Text Post'
        IMAGE = 'image', 'Image Post'
        AUDIO = 'audio', 'Audio Post'
        POLL = 'poll', 'Poll'
        SHARED_JOURNAL = 'shared_journal', 'Shared Journal Entry'
    
    class Visibility(models.TextChoices):
        PUBLIC = 'public', 'Public (All Users)'
        PATIENTS_ONLY = 'patients_only', 'Patients Only'
        FRIENDS_ONLY = 'friends_only', 'Friends Only'
        PRIVATE = 'private', 'Private (Draft)'
    
    class ModerationStatus(models.TextChoices):
        PENDING = 'pending', 'Pending Review'
        APPROVED = 'approved', 'Approved'
        FLAGGED = 'flagged', 'Flagged for Review'
        REMOVED = 'removed', 'Removed'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Author and space
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='forum_posts'
    )
    space = models.ForeignKey(
        ForumSpace,
        on_delete=models.CASCADE,
        related_name='posts'
    )
    
    # Content
    title = models.CharField(max_length=200, blank=True, help_text="Optional post title")
    content = models.TextField(help_text="Post content (supports markdown)")
    
    # Privacy and anonymity
    is_anonymous = models.BooleanField(default=False)
    visibility = models.CharField(
        max_length=20,
        choices=Visibility.choices,
        default=Visibility.PUBLIC
    )
    
    # Post type and media
    post_type = models.CharField(
        max_length=20,
        choices=PostType.choices,
        default=PostType.TEXT
    )
    image = models.ImageField(
        upload_to='forum_images/%Y/%m/%d/',
        blank=True,
        null=True,
        help_text="Image file for image posts"
    )
    audio = models.FileField(
        upload_to='forum_audio/%Y/%m/%d/',
        blank=True,
        null=True,
        help_text="Audio file for audio posts"
    )
    audio_duration = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text="Audio duration in seconds"
    )
    
    # Optional health data linking
    linked_journal_entry = models.ForeignKey(
        'journaling.JournalEntry',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        help_text="Optional linked journal entry"
    )
    linked_symptom_entry = models.ForeignKey(
        'journaling.SymptomEntry',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        help_text="Optional linked symptom entry"
    )
    show_health_badge = models.BooleanField(
        default=False,
        help_text="Show mood/health badge on post"
    )
    mood_at_post = models.CharField(
        max_length=1,
        blank=True,
        help_text="Mood level when post was created"
    )
    
    # Moderation
    is_pinned = models.BooleanField(default=False, help_text="Pinned by moderators")
    is_moderated = models.BooleanField(default=False)
    moderation_status = models.CharField(
        max_length=20,
        choices=ModerationStatus.choices,
        default=ModerationStatus.APPROVED
    )
    moderated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='moderated_posts'
    )
    moderated_at = models.DateTimeField(blank=True, null=True)
    
    # Engagement metrics
    view_count = models.PositiveIntegerField(default=0)
    like_count = models.PositiveIntegerField(default=0)
    reply_count = models.PositiveIntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'forum_post'
        verbose_name = 'Forum Post'
        verbose_name_plural = 'Forum Posts'
        indexes = [
            models.Index(fields=['author', 'space', 'created_at']),
            models.Index(fields=['visibility', 'moderation_status']),
            models.Index(fields=['is_pinned', 'created_at']),
            models.Index(fields=['space', 'created_at']),
        ]
        ordering = ['-is_pinned', '-created_at']
    
    def __str__(self):
        title = self.title or self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"{title} by {self.author.username if not self.is_anonymous else 'Anonymous'}"


class ForumReply(models.Model):
    """
    Replies to forum posts, supporting nested threading.
    """
    
    class ReplyType(models.TextChoices):
        TEXT = 'text', 'Text Reply'
        AUDIO = 'audio', 'Audio Reply'
        IMAGE = 'image', 'Image Reply'
    
    class ModerationStatus(models.TextChoices):
        PENDING = 'pending', 'Pending Review'
        APPROVED = 'approved', 'Approved'
        FLAGGED = 'flagged', 'Flagged for Review'
        REMOVED = 'removed', 'Removed'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Post and author
    post = models.ForeignKey(
        ForumPost,
        on_delete=models.CASCADE,
        related_name='replies'
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='forum_replies'
    )
    
    # Parent reply for threading
    parent_reply = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='child_replies'
    )
    
    # Content
    content = models.TextField(help_text="Reply content")
    is_anonymous = models.BooleanField(default=False)
    
    # Reply type and media
    reply_type = models.CharField(
        max_length=20,
        choices=ReplyType.choices,
        default=ReplyType.TEXT
    )
    audio = models.FileField(
        upload_to='forum_audio/%Y/%m/%d/',
        blank=True,
        null=True,
        help_text="Audio file for audio replies"
    )
    audio_duration = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text="Audio duration in seconds"
    )
    image = models.ImageField(
        upload_to='forum_images/%Y/%m/%d/',
        blank=True,
        null=True,
        help_text="Image file for image replies"
    )
    
    # Engagement
    like_count = models.PositiveIntegerField(default=0)
    
    # Moderation
    is_moderated = models.BooleanField(default=False)
    moderation_status = models.CharField(
        max_length=20,
        choices=ModerationStatus.choices,
        default=ModerationStatus.APPROVED
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'forum_reply'
        verbose_name = 'Forum Reply'
        verbose_name_plural = 'Forum Replies'
        indexes = [
            models.Index(fields=['post', 'created_at']),
            models.Index(fields=['author', 'created_at']),
        ]
        ordering = ['created_at']
    
    def __str__(self):
        content_preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"Reply to {self.post.title or self.post.content[:30]} by {self.author.username if not self.is_anonymous else 'Anonymous'}"


class ForumLike(models.Model):
    """
    Likes for posts and replies.
    """
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # User and content
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='forum_likes'
    )
    post = models.ForeignKey(
        ForumPost,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='likes'
    )
    reply = models.ForeignKey(
        ForumReply,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='likes'
    )
    
    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'forum_like'
        verbose_name = 'Forum Like'
        verbose_name_plural = 'Forum Likes'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'post'],
                name='unique_user_post_like',
                condition=models.Q(post__isnull=False)
            ),
            models.UniqueConstraint(
                fields=['user', 'reply'],
                name='unique_user_reply_like',
                condition=models.Q(reply__isnull=False)
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['post']),
            models.Index(fields=['reply']),
        ]
    
    def __str__(self):
        if self.post:
            return f"{self.user.username} likes post: {self.post.title or self.post.content[:30]}"
        else:
            return f"{self.user.username} likes reply: {self.reply.content[:30]}"


class FriendConnection(models.Model):
    """
    Friend connections between users for privacy controls.
    """
    
    class ConnectionStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        BLOCKED = 'blocked', 'Blocked'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Users
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='friendships_initiated'
    )
    friend = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='friendships_received'
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=ConnectionStatus.choices,
        default=ConnectionStatus.PENDING
    )
    
    # Timestamps
    requested_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'friend_connection'
        verbose_name = 'Friend Connection'
        verbose_name_plural = 'Friend Connections'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'friend'],
                name='unique_friend_connection'
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['friend', 'status']),
        ]
    
    def __str__(self):
        return f"{self.user.username} -> {self.friend.username} ({self.get_status_display()})"


class ForumNotification(models.Model):
    """
    In-app notifications for forum activities.
    """
    
    class NotificationType(models.TextChoices):
        NEW_REPLY = 'new_reply', 'New Reply'
        NEW_LIKE = 'new_like', 'New Like'
        FRIEND_REQUEST = 'friend_request', 'Friend Request'
        MENTION = 'mention', 'Mention'
        NEW_POST_IN_SPACE = 'new_post_in_space', 'New Post in Space'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Recipient and sender
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='forum_notifications'
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='sent_forum_notifications'
    )
    
    # Notification details
    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices
    )
    message = models.TextField(help_text="Notification message")
    
    # Related content
    post = models.ForeignKey(
        ForumPost,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='notifications'
    )
    reply = models.ForeignKey(
        ForumReply,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='notifications'
    )
    
    # Read status
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(blank=True, null=True)
    
    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'forum_notification'
        verbose_name = 'Forum Notification'
        verbose_name_plural = 'Forum Notifications'
        indexes = [
            models.Index(fields=['recipient', 'is_read', 'created_at']),
            models.Index(fields=['notification_type']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.notification_type} for {self.recipient.username}: {self.message[:50]}"


class SpaceMembership(models.Model):
    """
    User memberships in forum spaces.
    """
    
    class MembershipRole(models.TextChoices):
        MEMBER = 'member', 'Member'
        MODERATOR = 'moderator', 'Moderator'
        CREATOR = 'creator', 'Creator'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # User and space
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='space_memberships'
    )
    space = models.ForeignKey(
        ForumSpace,
        on_delete=models.CASCADE,
        related_name='memberships'
    )
    
    # Role and preferences
    role = models.CharField(
        max_length=20,
        choices=MembershipRole.choices,
        default=MembershipRole.MEMBER
    )
    is_muted = models.BooleanField(
        default=False,
        help_text="Mute notifications from this space"
    )
    
    # Timestamp
    joined_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'space_membership'
        verbose_name = 'Space Membership'
        verbose_name_plural = 'Space Memberships'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'space'],
                name='unique_space_membership'
            ),
        ]
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['space', 'role']),
        ]
    
    def __str__(self):
        return f"{self.user.username} in {self.space.name} ({self.get_role_display()})"


class ContentModeration(models.Model):
    """
    AI moderation and user reports for forum content.
    """
    
    class ContentType(models.TextChoices):
        POST = 'post', 'Post'
        REPLY = 'reply', 'Reply'
    
    class ModerationStatus(models.TextChoices):
        PENDING_REVIEW = 'pending_review', 'Pending Review'
        APPROVED = 'approved', 'Approved'
        REMOVED = 'removed', 'Removed'
        ESCALATED = 'escalated', 'Escalated'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Content reference
    content_type = models.CharField(
        max_length=10,
        choices=ContentType.choices
    )
    content_id = models.UUIDField(help_text="ID of the post or reply")
    
    # Reporter (if user-reported)
    flagged_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='reported_content'
    )
    
    # AI analysis
    ai_score = models.FloatField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="AI toxicity score (0-1)"
    )
    ai_categories = models.JSONField(
        default=list,
        help_text="List of flagged categories"
    )
    
    # Moderation decision
    status = models.CharField(
        max_length=20,
        choices=ModerationStatus.choices,
        default=ModerationStatus.PENDING_REVIEW
    )
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='moderated_content'
    )
    review_notes = models.TextField(
        blank=True,
        help_text="Moderator notes"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'content_moderation'
        verbose_name = 'Content Moderation'
        verbose_name_plural = 'Content Moderation'
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['ai_score']),
        ]
    
    def __str__(self):
        return f"{self.content_type} moderation: {self.get_status_display()}"