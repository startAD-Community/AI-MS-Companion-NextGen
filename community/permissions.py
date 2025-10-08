"""
Permission and privacy logic for Community Forum.
"""

from django.contrib.auth import get_user_model
from .models import FriendConnection, ForumPost, ForumReply, SpaceMembership

User = get_user_model()


def can_view_post(user, post):
    """
    Check if user can view a specific post based on visibility settings.
    """
    # Author can always view their own posts
    if post.author == user:
        return True
    
    # Check moderation status - only staff can view removed content
    if post.moderation_status == 'removed':
        return user.is_staff or getattr(user, 'role', None) in ['admin', 'clinician']
    
    # Check visibility settings
    if post.visibility == 'public':
        return True
    elif post.visibility == 'patients_only':
        return getattr(user, 'role', None) == 'patient' or user.is_staff or getattr(user, 'role', None) in ['admin', 'clinician']
    elif post.visibility == 'friends_only':
        return are_friends(user, post.author)
    elif post.visibility == 'private':
        return False
    
    return False


def can_view_reply(user, reply):
    """
    Check if user can view a specific reply.
    """
    # First check if user can view the parent post
    if not can_view_post(user, reply.post):
        return False
    
    # Check moderation status
    if reply.moderation_status == 'removed':
        return user.is_staff or user.role in ['admin', 'clinician']
    
    return True


def are_friends(user1, user2):
    """
    Check if two users are friends (accepted connection).
    """
    if user1 == user2:
        return True
    
    return FriendConnection.objects.filter(
        user=user1, friend=user2, status='accepted'
    ).exists() or FriendConnection.objects.filter(
        user=user2, friend=user1, status='accepted'
    ).exists()


def can_edit_post(user, post):
    """
    Check if user can edit a post.
    """
    # Author can edit their own posts
    if post.author == user:
        return True
    
    # Moderators can edit posts in spaces they moderate
    if is_space_moderator(user, post.space):
        return True
    
    # Admins and clinicians can edit any post
    if user.role in ['admin', 'clinician']:
        return True
    
    return False


def can_delete_post(user, post):
    """
    Check if user can delete a post.
    """
    # Author can delete their own posts
    if post.author == user:
        return True
    
    # Moderators can delete posts in spaces they moderate
    if is_space_moderator(user, post.space):
        return True
    
    # Admins and clinicians can delete any post
    if user.role in ['admin', 'clinician']:
        return True
    
    return False


def can_edit_reply(user, reply):
    """
    Check if user can edit a reply.
    """
    # Author can edit their own replies
    if reply.author == user:
        return True
    
    # Moderators can edit replies in spaces they moderate
    if is_space_moderator(user, reply.post.space):
        return True
    
    # Admins and clinicians can edit any reply
    if user.role in ['admin', 'clinician']:
        return True
    
    return False


def can_delete_reply(user, reply):
    """
    Check if user can delete a reply.
    """
    # Author can delete their own replies
    if reply.author == user:
        return True
    
    # Moderators can delete replies in spaces they moderate
    if is_space_moderator(user, reply.post.space):
        return True
    
    # Admins and clinicians can delete any reply
    if user.role in ['admin', 'clinician']:
        return True
    
    return False


def is_space_moderator(user, space):
    """
    Check if user is a moderator of a specific space.
    """
    try:
        membership = SpaceMembership.objects.get(user=user, space=space)
        return membership.role in ['moderator', 'creator']
    except SpaceMembership.DoesNotExist:
        return False


def can_join_space(user, space):
    """
    Check if user can join a space.
    """
    # Check if user is already a member
    if SpaceMembership.objects.filter(user=user, space=space).exists():
        return False
    
    # All authenticated users can join spaces
    return user.is_authenticated


def can_create_space(user):
    """
    Check if user can create a new space.
    """
    # All authenticated users can create spaces
    return user.is_authenticated


def can_moderate_content(user):
    """
    Check if user can moderate content.
    """
    return user.role in ['admin', 'clinician'] or user.is_staff


def can_send_friend_request(user, target_user):
    """
    Check if user can send a friend request to target user.
    """
    # Can't send friend request to self
    if user == target_user:
        return False
    
    # Check if connection already exists
    if FriendConnection.objects.filter(
        user=user, friend=target_user
    ).exists() or FriendConnection.objects.filter(
        user=target_user, friend=user
    ).exists():
        return False
    
    return True


def can_view_user_profile(user, target_user):
    """
    Check if user can view another user's forum profile.
    """
    # Users can always view their own profile
    if user == target_user:
        return True
    
    # Friends can view each other's profiles
    if are_friends(user, target_user):
        return True
    
    # Moderators and admins can view any profile
    if user.role in ['admin', 'clinician'] or user.is_staff:
        return True
    
    # For now, allow all users to view profiles (can be restricted later)
    return True


def get_visible_posts_for_user(user, queryset=None):
    """
    Get posts that are visible to a specific user.
    """
    from .models import ForumPost
    
    if queryset is None:
        queryset = ForumPost.objects.all()
    
    # Filter by moderation status
    queryset = queryset.filter(moderation_status='approved')
    
    # Handle anonymous users
    if not user.is_authenticated:
        return queryset.filter(visibility='public')
    
    # If user is staff, they can see all approved posts
    if user.is_staff or getattr(user, 'role', None) in ['admin', 'clinician']:
        return queryset
    
    # Filter by visibility
    visibility_filters = ['public']
    
    if getattr(user, 'role', None) == 'patient':
        visibility_filters.append('patients_only')
    
    # Add friends-only posts if user has friends
    if user.friendships_initiated.filter(status='accepted').exists() or user.friendships_received.filter(status='accepted').exists():
        visibility_filters.append('friends_only')
    
    return queryset.filter(visibility__in=visibility_filters)


def get_visible_replies_for_user(user, post):
    """
    Get replies that are visible to a specific user for a given post.
    """
    if not can_view_post(user, post):
        return ForumReply.objects.none()
    
    queryset = post.replies.filter(moderation_status='approved')
    
    # If user is staff, they can see all approved replies
    if user.is_staff or user.role in ['admin', 'clinician']:
        return queryset
    
    return queryset
