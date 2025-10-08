"""
Django signals for Community Forum notifications and moderation.
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import ForumPost, ForumReply, ForumLike, FriendConnection
from .notifications import (
    notify_new_reply, notify_new_like, notify_friend_request,
    notify_friend_accepted, notify_new_post_in_space
)
from .moderation import moderation_service

User = get_user_model()


@receiver(post_save, sender=ForumReply)
def handle_new_reply(sender, instance, created, **kwargs):
    """
    Handle new reply creation - send notification to post author.
    """
    if created:
        # Notify post author about new reply
        notify_new_reply(instance.post, instance)
        
        # Auto-moderate the reply
        moderation_service.moderate_reply(instance)


@receiver(post_save, sender=ForumLike)
def handle_new_like(sender, instance, created, **kwargs):
    """
    Handle new like creation - send notification to content author.
    """
    if created:
        # Notify content author about new like
        if instance.post:
            notify_new_like(instance.post, instance.user)
        elif instance.reply:
            notify_new_like(instance.reply, instance.user)


@receiver(post_save, sender=FriendConnection)
def handle_friend_connection(sender, instance, created, **kwargs):
    """
    Handle friend connection changes - send appropriate notifications.
    """
    if created:
        # New friend request
        notify_friend_request(instance)
    else:
        # Check if status changed to accepted
        if instance.status == 'accepted' and instance.accepted_at:
            notify_friend_accepted(instance)


@receiver(post_save, sender=ForumPost)
def handle_new_post(sender, instance, created, **kwargs):
    """
    Handle new post creation - auto-moderate and notify space members.
    """
    if created:
        # Auto-moderate the post
        moderation_service.moderate_post(instance)
        
        # Notify space members about new post
        notify_new_post_in_space(instance.space, instance)


@receiver(pre_save, sender=ForumPost)
def update_post_metrics(sender, instance, **kwargs):
    """
    Update post metrics before saving.
    """
    if instance.pk:
        # Update like count
        instance.like_count = instance.likes.count()
        
        # Update reply count
        instance.reply_count = instance.replies.count()


@receiver(pre_save, sender=ForumReply)
def update_reply_metrics(sender, instance, **kwargs):
    """
    Update reply metrics before saving.
    """
    if instance.pk:
        # Update like count
        instance.like_count = instance.likes.count()


@receiver(post_save, sender=ForumPost)
def update_space_post_count(sender, instance, created, **kwargs):
    """
    Update space post count when posts are created/deleted.
    """
    if created:
        # Increment post count
        instance.space.post_count += 1
        instance.space.save(update_fields=['post_count'])
    elif instance._state.adding is False:
        # Check if post was deleted (this is tricky with Django signals)
        # We'll handle this in the delete view instead
        pass


@receiver(post_save, sender=ForumReply)
def update_post_reply_count(sender, instance, created, **kwargs):
    """
    Update post reply count when replies are created.
    """
    if created:
        # Increment reply count on parent post
        instance.post.reply_count += 1
        instance.post.save(update_fields=['reply_count'])


@receiver(post_save, sender=ForumLike)
def update_content_like_count(sender, instance, created, **kwargs):
    """
    Update like count on posts/replies when likes are created.
    """
    if created:
        if instance.post:
            # Increment like count on post
            instance.post.like_count += 1
            instance.post.save(update_fields=['like_count'])
        elif instance.reply:
            # Increment like count on reply
            instance.reply.like_count += 1
            instance.reply.save(update_fields=['like_count'])


# Note: We'll need to handle delete signals separately in views
# since Django doesn't have a reliable way to detect deletions in signals
