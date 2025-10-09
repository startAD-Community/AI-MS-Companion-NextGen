"""
Views for Community Forum functionality.
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden
from django.core.paginator import Paginator
from django.db.models import Q, Count, Prefetch
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import get_user_model
from django.db import transaction

from .models import (
    ForumSpace, ForumPost, ForumReply, ForumLike, FriendConnection,
    ForumNotification, SpaceMembership, ContentModeration
)
from .permissions import (
    can_view_post, can_edit_post, can_delete_post, can_edit_reply,
    can_delete_reply, can_join_space, can_create_space, can_moderate_content,
    can_send_friend_request, can_view_user_profile, get_visible_posts_for_user,
    get_visible_replies_for_user
)
from .notifications import (
    get_unread_notification_count, mark_notification_read,
    mark_all_notifications_read, get_user_notifications
)
from .moderation import moderation_service

User = get_user_model()


def forum_home(request):
    """
    Forum homepage showing all spaces and trending posts.
    """
    # Get all active spaces
    spaces = ForumSpace.objects.filter(is_active=True).annotate(
        recent_posts=Count('posts', filter=Q(posts__created_at__gte=timezone.now() - timezone.timedelta(days=7)))
    ).order_by('-member_count', '-recent_posts')
    
    # Get trending posts (most liked in last 7 days)
    trending_posts = ForumPost.objects.filter(
        created_at__gte=timezone.now() - timezone.timedelta(days=7),
        moderation_status='approved'
    ).annotate(
        recent_likes=Count('likes', filter=Q(likes__created_at__gte=timezone.now() - timezone.timedelta(days=7)))
    ).order_by('-recent_likes', '-like_count')[:5]
    
    # Get user's joined spaces if authenticated
    user_spaces = []
    if request.user.is_authenticated:
        user_spaces = SpaceMembership.objects.filter(
            user=request.user
        ).select_related('space').order_by('-joined_at')[:5]
    
    context = {
        'spaces': spaces,
        'trending_posts': trending_posts,
        'user_spaces': user_spaces,
    }
    
    return render(request, 'community/forum_home.html', context)


def space_detail(request, space_id):
    """
    View posts in a specific space.
    """
    space = get_object_or_404(ForumSpace, id=space_id, is_active=True)
    
    # Check if user is member of space
    is_member = False
    if request.user.is_authenticated:
        is_member = SpaceMembership.objects.filter(
            user=request.user, space=space
        ).exists()
    
    # Get posts visible to user
    posts = get_visible_posts_for_user(request.user).filter(space=space)
    
    # Apply filters
    filter_type = request.GET.get('filter', 'recent')
    if filter_type == 'popular':
        posts = posts.order_by('-like_count', '-reply_count', '-created_at')
    elif filter_type == 'pinned':
        posts = posts.filter(is_pinned=True).order_by('-created_at')
    else:  # recent
        posts = posts.order_by('-is_pinned', '-created_at')
    
    # Pagination
    paginator = Paginator(posts, 20)
    page_number = request.GET.get('page')
    posts_page = paginator.get_page(page_number)
    
    context = {
        'space': space,
        'posts': posts_page,
        'is_member': is_member,
        'filter_type': filter_type,
    }
    
    return render(request, 'community/space_detail.html', context)


@login_required
def space_create(request):
    """
    Create a new forum space.
    """
    if not can_create_space(request.user):
        return HttpResponseForbidden("You don't have permission to create spaces.")
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        space_type = request.POST.get('space_type', 'general')
        icon = request.POST.get('icon', '💬')
        
        if not name or not description:
            messages.error(request, 'Name and description are required.')
        else:
            try:
                space = ForumSpace.objects.create(
                    name=name,
                    description=description,
                    space_type=space_type,
                    icon=icon,
                    created_by=request.user
                )
                
                # Auto-join the creator as space creator
                SpaceMembership.objects.create(
                    user=request.user,
                    space=space,
                    role='creator'
                )
                
                messages.success(request, f'Space "{space.name}" created successfully!')
                return redirect('space_detail', space_id=space.id)
                
            except Exception as e:
                messages.error(request, f'Error creating space: {str(e)}')
    
    context = {
        'space_types': ForumSpace.SpaceType.choices,
    }
    
    return render(request, 'community/space_create.html', context)


@login_required
@require_http_methods(["POST"])
def space_join(request, space_id):
    """
    Join a forum space.
    """
    space = get_object_or_404(ForumSpace, id=space_id, is_active=True)
    
    if not can_join_space(request.user, space):
        messages.error(request, "You can't join this space.")
        return redirect('space_detail', space_id=space_id)
    
    try:
        SpaceMembership.objects.create(
            user=request.user,
            space=space,
            role='member'
        )
        
        # Update member count
        space.member_count += 1
        space.save(update_fields=['member_count'])
        
        messages.success(request, f'You joined "{space.name}"!')
    except Exception as e:
        messages.error(request, f'Error joining space: {str(e)}')
    
    return redirect('space_detail', space_id=space_id)


@login_required
@require_http_methods(["POST"])
def space_leave(request, space_id):
    """
    Leave a forum space.
    """
    space = get_object_or_404(ForumSpace, id=space_id)
    
    try:
        membership = SpaceMembership.objects.get(user=request.user, space=space)
        membership.delete()
        
        # Update member count
        space.member_count = max(0, space.member_count - 1)
        space.save(update_fields=['member_count'])
        
        messages.success(request, f'You left "{space.name}".')
    except SpaceMembership.DoesNotExist:
        messages.error(request, "You're not a member of this space.")
    except Exception as e:
        messages.error(request, f'Error leaving space: {str(e)}')
    
    return redirect('space_detail', space_id=space_id)


@login_required
def post_create(request, space_id):
    """
    Create a new post in a space.
    """
    space = get_object_or_404(ForumSpace, id=space_id, is_active=True)
    
    # Check if user is member of space
    if not SpaceMembership.objects.filter(user=request.user, space=space).exists():
        messages.error(request, "You must join this space to create posts.")
        return redirect('space_detail', space_id=space_id)
    
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        content = request.POST.get('content', '').strip()
        visibility = request.POST.get('visibility', 'public')
        is_anonymous = request.POST.get('is_anonymous') == 'on'
        post_type = request.POST.get('post_type', 'text')
        show_health_badge = request.POST.get('show_health_badge') == 'on'
        
        if not content:
            messages.error(request, 'Content is required.')
        else:
            try:
                post = ForumPost.objects.create(
                    author=request.user,
                    space=space,
                    title=title,
                    content=content,
                    visibility=visibility,
                    is_anonymous=is_anonymous,
                    post_type=post_type,
                    show_health_badge=show_health_badge
                )
                
                # Handle file uploads
                if 'image' in request.FILES and post_type == 'image':
                    post.image = request.FILES['image']
                    post.save()
                
                if 'audio' in request.FILES and post_type == 'audio':
                    post.audio = request.FILES['audio']
                    # You might want to calculate duration here
                    post.save()
                
                messages.success(request, 'Post created successfully!')
                return redirect('post_detail', post_id=post.id)
                
            except Exception as e:
                messages.error(request, f'Error creating post: {str(e)}')
    
    context = {
        'space': space,
        'visibility_choices': ForumPost.Visibility.choices,
        'post_types': ForumPost.PostType.choices,
    }
    
    return render(request, 'community/post_create.html', context)


def post_detail(request, post_id):
    """
    View a specific post with its replies.
    """
    post = get_object_or_404(ForumPost, id=post_id)
    
    # Check if user can view this post
    if not can_view_post(request.user, post):
        messages.error(request, "You don't have permission to view this post.")
        return redirect('forum_home')
    
    # Increment view count
    post.view_count += 1
    post.save(update_fields=['view_count'])
    
    # Get visible replies
    replies = get_visible_replies_for_user(request.user, post)
    
    # Check if user has liked this post
    user_liked = False
    if request.user.is_authenticated:
        user_liked = ForumLike.objects.filter(
            user=request.user, post=post
        ).exists()
    
    context = {
        'post': post,
        'replies': replies,
        'user_liked': user_liked,
    }
    
    return render(request, 'community/post_detail.html', context)


@login_required
def post_edit(request, post_id):
    """
    Edit a post (author only, within 24 hours).
    """
    post = get_object_or_404(ForumPost, id=post_id)
    
    if not can_edit_post(request.user, post):
        messages.error(request, "You don't have permission to edit this post.")
        return redirect('post_detail', post_id=post_id)
    
    # Check if post is too old to edit (24 hours)
    if timezone.now() - post.created_at > timezone.timedelta(hours=24):
        messages.error(request, "You can only edit posts within 24 hours of creation.")
        return redirect('post_detail', post_id=post_id)
    
    if request.method == 'POST':
        post.title = request.POST.get('title', '').strip()
        post.content = request.POST.get('content', '').strip()
        post.visibility = request.POST.get('visibility', 'public')
        post.is_anonymous = request.POST.get('is_anonymous') == 'on'
        post.show_health_badge = request.POST.get('show_health_badge') == 'on'
        
        if not post.content:
            messages.error(request, 'Content is required.')
        else:
            post.save()
            messages.success(request, 'Post updated successfully!')
            return redirect('post_detail', post_id=post_id)
    
    context = {
        'post': post,
        'visibility_choices': ForumPost.Visibility.choices,
    }
    
    return render(request, 'community/post_edit.html', context)


@login_required
@require_http_methods(["POST"])
def post_delete(request, post_id):
    """
    Delete a post.
    """
    post = get_object_or_404(ForumPost, id=post_id)
    
    if not can_delete_post(request.user, post):
        messages.error(request, "You don't have permission to delete this post.")
        return redirect('post_detail', post_id=post_id)
    
    space_id = post.space.id
    post.delete()
    
    # Update space post count
    space = ForumSpace.objects.get(id=space_id)
    space.post_count = max(0, space.post_count - 1)
    space.save(update_fields=['post_count'])
    
    messages.success(request, 'Post deleted successfully.')
    return redirect('space_detail', space_id=space_id)


@login_required
@require_http_methods(["POST"])
def post_like(request, post_id):
    """
    Like or unlike a post.
    """
    post = get_object_or_404(ForumPost, id=post_id)
    
    if not can_view_post(request.user, post):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        like, created = ForumLike.objects.get_or_create(
            user=request.user,
            post=post
        )
        
        if created:
            # Update like count
            post.like_count += 1
            post.save(update_fields=['like_count'])
            liked = True
        else:
            # Unlike
            like.delete()
            post.like_count = max(0, post.like_count - 1)
            post.save(update_fields=['like_count'])
            liked = False
        
        return JsonResponse({
            'liked': liked,
            'like_count': post.like_count
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def reply_create(request, post_id):
    """
    Create a reply to a post.
    """
    post = get_object_or_404(ForumPost, id=post_id)
    
    if not can_view_post(request.user, post):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    content = request.POST.get('content', '').strip()
    is_anonymous = request.POST.get('is_anonymous') == 'on'
    reply_type = request.POST.get('reply_type', 'text')
    parent_reply_id = request.POST.get('parent_reply_id')
    
    if not content:
        return JsonResponse({'error': 'Content is required'}, status=400)
    
    try:
        parent_reply = None
        if parent_reply_id:
            parent_reply = ForumReply.objects.get(id=parent_reply_id, post=post)
        
        reply = ForumReply.objects.create(
            post=post,
            author=request.user,
            parent_reply=parent_reply,
            content=content,
            is_anonymous=is_anonymous,
            reply_type=reply_type
        )
        
        # Handle file uploads
        if 'audio' in request.FILES and reply_type == 'audio':
            reply.audio = request.FILES['audio']
            reply.save()
        
        if 'image' in request.FILES and reply_type == 'image':
            reply.image = request.FILES['image']
            reply.save()
        
        # Update post reply count
        post.reply_count += 1
        post.save(update_fields=['reply_count'])
        
        return JsonResponse({
            'success': True,
            'reply_id': str(reply.id),
            'message': 'Reply created successfully'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def reply_like(request, reply_id):
    """
    Like or unlike a reply.
    """
    reply = get_object_or_404(ForumReply, id=reply_id)
    
    if not can_view_reply(request.user, reply):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        like, created = ForumLike.objects.get_or_create(
            user=request.user,
            reply=reply
        )
        
        if created:
            reply.like_count += 1
            reply.save(update_fields=['like_count'])
            liked = True
        else:
            like.delete()
            reply.like_count = max(0, reply.like_count - 1)
            reply.save(update_fields=['like_count'])
            liked = False
        
        return JsonResponse({
            'liked': liked,
            'like_count': reply.like_count
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def reply_delete(request, reply_id):
    """
    Delete a reply.
    """
    reply = get_object_or_404(ForumReply, id=reply_id)
    
    if not can_delete_reply(request.user, reply):
        messages.error(request, "You don't have permission to delete this reply.")
        return redirect('post_detail', post_id=reply.post.id)
    
    post = reply.post
    reply.delete()
    
    # Update post reply count
    post.reply_count = max(0, post.reply_count - 1)
    post.save(update_fields=['reply_count'])
    
    messages.success(request, 'Reply deleted successfully.')
    return redirect('post_detail', post_id=post.id)


@login_required
def friends_list(request):
    """
    View friends and pending friend requests.
    """
    # Get user's friends
    friends = FriendConnection.objects.filter(
        Q(user=request.user, status='accepted') | Q(friend=request.user, status='accepted')
    ).select_related('user', 'friend')
    
    # Get pending requests (received)
    pending_received = FriendConnection.objects.filter(
        friend=request.user, status='pending'
    ).select_related('user')
    
    # Get pending requests (sent)
    pending_sent = FriendConnection.objects.filter(
        user=request.user, status='pending'
    ).select_related('friend')
    
    context = {
        'friends': friends,
        'pending_received': pending_received,
        'pending_sent': pending_sent,
    }
    
    return render(request, 'community/friends_list.html', context)


@login_required
@require_http_methods(["POST"])
def friend_request(request, user_id):
    """
    Send a friend request.
    """
    target_user = get_object_or_404(User, id=user_id)
    
    if not can_send_friend_request(request.user, target_user):
        messages.error(request, "You can't send a friend request to this user.")
        return redirect('friends_list')
    
    try:
        FriendConnection.objects.create(
            user=request.user,
            friend=target_user,
            status='pending'
        )
        messages.success(request, f'Friend request sent to {target_user.username}.')
    except Exception as e:
        messages.error(request, f'Error sending friend request: {str(e)}')
    
    return redirect('friends_list')


@login_required
@require_http_methods(["POST"])
def friend_accept(request, connection_id):
    """
    Accept a friend request.
    """
    connection = get_object_or_404(
        FriendConnection,
        id=connection_id,
        friend=request.user,
        status='pending'
    )
    
    try:
        connection.status = 'accepted'
        connection.accepted_at = timezone.now()
        connection.save()
        messages.success(request, f'You are now friends with {connection.user.username}.')
    except Exception as e:
        messages.error(request, f'Error accepting friend request: {str(e)}')
    
    return redirect('friends_list')


@login_required
@require_http_methods(["POST"])
def friend_decline(request, connection_id):
    """
    Decline a friend request.
    """
    connection = get_object_or_404(
        FriendConnection,
        id=connection_id,
        friend=request.user,
        status='pending'
    )
    
    try:
        connection.delete()
        messages.success(request, 'Friend request declined.')
    except Exception as e:
        messages.error(request, f'Error declining friend request: {str(e)}')
    
    return redirect('friends_list')


@login_required
@require_http_methods(["POST"])
def friend_remove(request, connection_id):
    """
    Remove a friend.
    """
    connection = get_object_or_404(
        FriendConnection,
        id=connection_id,
        status='accepted'
    )
    
    # Check if user is part of this connection
    if connection.user != request.user and connection.friend != request.user:
        messages.error(request, "You don't have permission to remove this friend.")
        return redirect('friends_list')
    
    try:
        friend_name = connection.friend.username if connection.user == request.user else connection.user.username
        connection.delete()
        messages.success(request, f'You are no longer friends with {friend_name}.')
    except Exception as e:
        messages.error(request, f'Error removing friend: {str(e)}')
    
    return redirect('friends_list')


@login_required
def notifications_list(request):
    """
    View all notifications.
    """
    notifications = get_user_notifications(request.user, limit=100)
    
    context = {
        'notifications': notifications,
    }
    
    return render(request, 'community/notifications.html', context)


@login_required
def notifications_unread_count(request):
    """
    Get unread notification count (AJAX).
    """
    count = get_unread_notification_count(request.user)
    return JsonResponse({'count': count})


@login_required
@require_http_methods(["POST"])
def notification_mark_read(request, notification_id):
    """
    Mark a notification as read.
    """
    notification = get_object_or_404(ForumNotification, id=notification_id, recipient=request.user)
    mark_notification_read(notification, request.user)
    return JsonResponse({'success': True})


@login_required
@require_http_methods(["POST"])
def notifications_mark_all_read(request):
    """
    Mark all notifications as read.
    """
    mark_all_notifications_read(request.user)
    messages.success(request, 'All notifications marked as read.')
    return redirect('notifications_list')


@login_required
def user_forum_profile(request, user_id):
    """
    View user's forum profile and activity.
    """
    target_user = get_object_or_404(User, id=user_id)
    
    if not can_view_user_profile(request.user, target_user):
        messages.error(request, "You don't have permission to view this profile.")
        return redirect('forum_home')
    
    # Get user's posts (visible to current user)
    posts = get_visible_posts_for_user(request.user).filter(author=target_user)
    
    # Get user's spaces
    spaces = SpaceMembership.objects.filter(user=target_user).select_related('space')
    
    # Check if users are friends
    are_friends = False
    if request.user.is_authenticated and request.user != target_user:
        are_friends = FriendConnection.objects.filter(
            Q(user=request.user, friend=target_user, status='accepted') |
            Q(user=target_user, friend=request.user, status='accepted')
        ).exists()
    
    context = {
        'target_user': target_user,
        'posts': posts[:10],  # Limit to recent posts
        'spaces': spaces,
        'are_friends': are_friends,
    }
    
    return render(request, 'community/user_profile.html', context)


@login_required
def my_posts(request):
    """
    View user's own posts.
    """
    posts = ForumPost.objects.filter(author=request.user).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(posts, 20)
    page_number = request.GET.get('page')
    posts_page = paginator.get_page(page_number)
    
    context = {
        'posts': posts_page,
    }
    
    return render(request, 'community/my_posts.html', context)


@login_required
def moderation_queue(request):
    """
    View content pending moderation (admins/clinicians only).
    """
    if not can_moderate_content(request.user):
        messages.error(request, "You don't have permission to access moderation.")
        return redirect('forum_home')
    
    # Get pending moderation items
    pending_items = moderation_service.get_moderation_queue('pending_review')
    
    context = {
        'pending_items': pending_items,
    }
    
    return render(request, 'community/moderation_queue.html', context)


@login_required
@require_http_methods(["POST"])
def moderate_content(request, content_type, content_id):
    """
    Approve or remove content (admins/clinicians only).
    """
    if not can_moderate_content(request.user):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    action = request.POST.get('action')
    notes = request.POST.get('notes', '')
    
    try:
        moderation = ContentModeration.objects.get(
            content_type=content_type,
            content_id=content_id
        )
        
        if action == 'approve':
            moderation_service.approve_content(moderation, request.user, notes)
            message = 'Content approved successfully.'
        elif action == 'remove':
            moderation_service.remove_content(moderation, request.user, notes)
            message = 'Content removed successfully.'
        else:
            return JsonResponse({'error': 'Invalid action'}, status=400)
        
        return JsonResponse({'success': True, 'message': message})
        
    except ContentModeration.DoesNotExist:
        return JsonResponse({'error': 'Moderation record not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def report_content(request, content_type, content_id):
    """
    Report inappropriate content.
    """
    reason = request.POST.get('reason', '')
    
    try:
        ContentModeration.objects.create(
            content_type=content_type,
            content_id=content_id,
            flagged_by=request.user,
            status='pending_review'
        )
        
        messages.success(request, 'Content reported successfully. Thank you for helping keep our community safe.')
        
    except Exception as e:
        messages.error(request, f'Error reporting content: {str(e)}')
    
    return redirect(request.META.get('HTTP_REFERER', 'forum_home'))