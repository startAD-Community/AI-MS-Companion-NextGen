"""
URL configuration for Community Forum.
"""

from django.urls import path
from . import views

urlpatterns = [
    # Home
    path('', views.forum_home, name='forum_home'),
    
    # Spaces
    path('space/create/', views.space_create, name='space_create'),
    path('space/<uuid:space_id>/', views.space_detail, name='space_detail'),
    path('space/<uuid:space_id>/join/', views.space_join, name='space_join'),
    path('space/<uuid:space_id>/leave/', views.space_leave, name='space_leave'),
    
    # Posts
    path('space/<uuid:space_id>/post/create/', views.post_create, name='post_create'),
    path('post/<uuid:post_id>/', views.post_detail, name='post_detail'),
    path('post/<uuid:post_id>/edit/', views.post_edit, name='post_edit'),
    path('post/<uuid:post_id>/delete/', views.post_delete, name='post_delete'),
    path('post/<uuid:post_id>/like/', views.post_like, name='post_like'),
    
    # Replies
    path('post/<uuid:post_id>/reply/', views.reply_create, name='reply_create'),
    path('reply/<uuid:reply_id>/like/', views.reply_like, name='reply_like'),
    path('reply/<uuid:reply_id>/delete/', views.reply_delete, name='reply_delete'),
    
    # Friends
    path('friends/', views.friends_list, name='friends_list'),
    path('friend/request/<uuid:user_id>/', views.friend_request, name='friend_request'),
    path('friend/accept/<uuid:connection_id>/', views.friend_accept, name='friend_accept'),
    path('friend/decline/<uuid:connection_id>/', views.friend_decline, name='friend_decline'),
    path('friend/remove/<uuid:connection_id>/', views.friend_remove, name='friend_remove'),
    
    # Notifications
    path('notifications/', views.notifications_list, name='notifications_list'),
    path('notifications/unread-count/', views.notifications_unread_count, name='notifications_unread_count'),
    path('notifications/<uuid:notification_id>/read/', views.notification_mark_read, name='notification_mark_read'),
    path('notifications/mark-all-read/', views.notifications_mark_all_read, name='notifications_mark_all_read'),
    
    # User Profile
    path('user/<uuid:user_id>/', views.user_forum_profile, name='user_forum_profile'),
    path('my-posts/', views.my_posts, name='my_posts'),
    
    # Moderation
    path('moderation/', views.moderation_queue, name='moderation_queue'),
    path('moderation/<str:content_type>/<uuid:content_id>/', views.moderate_content, name='moderate_content'),
    path('report/<str:content_type>/<uuid:content_id>/', views.report_content, name='report_content'),
]
