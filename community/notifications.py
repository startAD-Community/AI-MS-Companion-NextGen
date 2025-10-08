"""
Notification management for Community Forum.
"""

from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import ForumNotification, ForumPost, ForumReply, FriendConnection

User = get_user_model()


def create_notification(recipient, sender, notification_type, message, post=None, reply=None):
    """
    Create a forum notification for a user.
    """
    # Check user notification preferences
    if not should_send_notification(recipient, notification_type):
        return None
    
    notification = ForumNotification.objects.create(
        recipient=recipient,
        sender=sender,
        notification_type=notification_type,
        message=message,
        post=post,
        reply=reply
    )
    
    return notification


def should_send_notification(user, notification_type):
    """
    Check if user should receive a notification based on their preferences.
    """
    # Get user's notification preferences
    try:
        preferences = getattr(user.profile, 'notification_preferences', {})
    except AttributeError:
        # User doesn't have a profile, use defaults
        preferences = {}
    
    # Default preferences
    default_preferences = {
        'forum_replies': True,
        'forum_likes': False,
        'friend_requests': True,
        'mentions': True,
        'new_posts_in_spaces': 'digest'
    }
    
    # Merge with user preferences
    preferences = {**default_preferences, **preferences}
    
    # Check specific notification type
    if notification_type == 'new_reply':
        return preferences.get('forum_replies', True)
    elif notification_type == 'new_like':
        return preferences.get('forum_likes', False)
    elif notification_type == 'friend_request':
        return preferences.get('friend_requests', True)
    elif notification_type == 'mention':
        return preferences.get('mentions', True)
    elif notification_type == 'new_post_in_space':
        return preferences.get('new_posts_in_spaces', 'digest') in ['instant', 'digest']
    
    return True


def notify_new_reply(post, reply):
    """
    Notify post author about new reply.
    """
    if reply.author == post.author:
        return  # Don't notify self
    
    message = f"{reply.author.username if not reply.is_anonymous else 'Anonymous'} replied to your post"
    create_notification(
        recipient=post.author,
        sender=reply.author,
        notification_type='new_reply',
        message=message,
        post=post,
        reply=reply
    )


def notify_new_like(content, liker):
    """
    Notify content author about new like.
    """
    if isinstance(content, ForumPost):
        author = content.author
        content_type = 'post'
    elif isinstance(content, ForumReply):
        author = content.author
        content_type = 'reply'
    else:
        return
    
    if liker == author:
        return  # Don't notify self
    
    message = f"{liker.username} liked your {content_type}"
    create_notification(
        recipient=author,
        sender=liker,
        notification_type='new_like',
        message=message,
        post=content if content_type == 'post' else content.post,
        reply=content if content_type == 'reply' else None
    )


def notify_friend_request(connection):
    """
    Notify user about friend request.
    """
    message = f"{connection.user.username} sent you a friend request"
    create_notification(
        recipient=connection.friend,
        sender=connection.user,
        notification_type='friend_request',
        message=message
    )


def notify_friend_accepted(connection):
    """
    Notify user that friend request was accepted.
    """
    message = f"{connection.friend.username} accepted your friend request"
    create_notification(
        recipient=connection.user,
        sender=connection.friend,
        notification_type='friend_request',
        message=message
    )


def notify_mention(user, content, mentioner):
    """
    Notify user about mention in content.
    """
    if user == mentioner:
        return  # Don't notify self
    
    if isinstance(content, ForumPost):
        message = f"{mentioner.username} mentioned you in a post"
        post = content
        reply = None
    elif isinstance(content, ForumReply):
        message = f"{mentioner.username} mentioned you in a reply"
        post = content.post
        reply = content
    else:
        return
    
    create_notification(
        recipient=user,
        sender=mentioner,
        notification_type='mention',
        message=message,
        post=post,
        reply=reply
    )


def notify_new_post_in_space(space, post):
    """
    Notify space members about new post (if they have digest notifications).
    """
    from .models import SpaceMembership
    
    # Get members who want instant notifications
    memberships = SpaceMembership.objects.filter(
        space=space,
        is_muted=False
    ).exclude(user=post.author)  # Don't notify the author
    
    for membership in memberships:
        user = membership.user
        preferences = getattr(user.profile, 'notification_preferences', {})
        
        # Only send instant notifications
        if preferences.get('new_posts_in_spaces', 'digest') == 'instant':
            message = f"New post in {space.name}: {post.title or post.content[:50]}"
            create_notification(
                recipient=user,
                sender=post.author,
                notification_type='new_post_in_space',
                message=message,
                post=post
            )


def get_unread_notification_count(user):
    """
    Get count of unread notifications for user.
    """
    return ForumNotification.objects.filter(
        recipient=user,
        is_read=False
    ).count()


def mark_notification_read(notification, user):
    """
    Mark a notification as read.
    """
    if notification.recipient == user:
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save()


def mark_all_notifications_read(user):
    """
    Mark all notifications as read for user.
    """
    ForumNotification.objects.filter(
        recipient=user,
        is_read=False
    ).update(
        is_read=True,
        read_at=timezone.now()
    )


def get_user_notifications(user, limit=50):
    """
    Get recent notifications for user.
    """
    return ForumNotification.objects.filter(
        recipient=user
    ).select_related(
        'sender', 'post', 'reply'
    ).order_by('-created_at')[:limit]


def cleanup_old_notifications(days=30):
    """
    Clean up old read notifications.
    """
    cutoff_date = timezone.now() - timezone.timedelta(days=days)
    deleted_count, _ = ForumNotification.objects.filter(
        is_read=True,
        created_at__lt=cutoff_date
    ).delete()
    return deleted_count
