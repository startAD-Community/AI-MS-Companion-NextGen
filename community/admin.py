"""
Admin interface for Community Forum models.
"""

from django.contrib import admin
from .models import (
    ForumSpace, ForumPost, ForumReply, ForumLike, FriendConnection,
    ForumNotification, SpaceMembership, ContentModeration
)


@admin.register(ForumSpace)
class ForumSpaceAdmin(admin.ModelAdmin):
    list_display = ['name', 'space_type', 'member_count', 'post_count', 'is_active', 'created_at']
    list_filter = ['space_type', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['member_count', 'post_count', 'created_at', 'updated_at']
    ordering = ['-created_at']


@admin.register(ForumPost)
class ForumPostAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'space', 'visibility', 'moderation_status', 'is_anonymous', 'created_at']
    list_filter = ['visibility', 'moderation_status', 'post_type', 'is_anonymous', 'is_pinned', 'created_at']
    search_fields = ['title', 'content', 'author__username', 'author__email']
    readonly_fields = ['view_count', 'like_count', 'reply_count', 'created_at', 'updated_at']
    raw_id_fields = ['author', 'space', 'linked_journal_entry', 'linked_symptom_entry']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Content', {
            'fields': ('author', 'space', 'title', 'content', 'post_type')
        }),
        ('Media', {
            'fields': ('image', 'audio', 'audio_duration'),
            'classes': ('collapse',)
        }),
        ('Privacy', {
            'fields': ('is_anonymous', 'visibility')
        }),
        ('Health Data', {
            'fields': ('linked_journal_entry', 'linked_symptom_entry', 'show_health_badge', 'mood_at_post'),
            'classes': ('collapse',)
        }),
        ('Moderation', {
            'fields': ('is_pinned', 'is_moderated', 'moderation_status', 'moderated_by', 'moderated_at')
        }),
        ('Metrics', {
            'fields': ('view_count', 'like_count', 'reply_count'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ForumReply)
class ForumReplyAdmin(admin.ModelAdmin):
    list_display = ['content_preview', 'author', 'post', 'reply_type', 'moderation_status', 'is_anonymous', 'created_at']
    list_filter = ['reply_type', 'moderation_status', 'is_anonymous', 'created_at']
    search_fields = ['content', 'author__username', 'post__title', 'post__content']
    readonly_fields = ['like_count', 'created_at', 'updated_at']
    raw_id_fields = ['author', 'post', 'parent_reply']
    ordering = ['-created_at']
    
    def content_preview(self, obj):
        return obj.content[:50] + "..." if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content Preview'


@admin.register(ForumLike)
class ForumLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'content_type', 'content_preview', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email']
    raw_id_fields = ['user', 'post', 'reply']
    ordering = ['-created_at']
    
    def content_type(self, obj):
        return 'Post' if obj.post else 'Reply'
    content_type.short_description = 'Content Type'
    
    def content_preview(self, obj):
        if obj.post:
            return obj.post.title or obj.post.content[:30]
        else:
            return obj.reply.content[:30]
    content_preview.short_description = 'Content'


@admin.register(FriendConnection)
class FriendConnectionAdmin(admin.ModelAdmin):
    list_display = ['user', 'friend', 'status', 'requested_at', 'accepted_at']
    list_filter = ['status', 'requested_at', 'accepted_at']
    search_fields = ['user__username', 'user__email', 'friend__username', 'friend__email']
    raw_id_fields = ['user', 'friend']
    ordering = ['-requested_at']


@admin.register(ForumNotification)
class ForumNotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'notification_type', 'message_preview', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['recipient__username', 'recipient__email', 'message']
    raw_id_fields = ['recipient', 'sender', 'post', 'reply']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    
    def message_preview(self, obj):
        return obj.message[:50] + "..." if len(obj.message) > 50 else obj.message
    message_preview.short_description = 'Message'


@admin.register(SpaceMembership)
class SpaceMembershipAdmin(admin.ModelAdmin):
    list_display = ['user', 'space', 'role', 'is_muted', 'joined_at']
    list_filter = ['role', 'is_muted', 'joined_at']
    search_fields = ['user__username', 'user__email', 'space__name']
    raw_id_fields = ['user', 'space']
    ordering = ['-joined_at']


@admin.register(ContentModeration)
class ContentModerationAdmin(admin.ModelAdmin):
    list_display = ['content_type', 'content_id', 'ai_score', 'status', 'flagged_by', 'reviewed_by', 'created_at']
    list_filter = ['content_type', 'status', 'created_at']
    search_fields = ['content_id', 'flagged_by__username', 'reviewed_by__username', 'review_notes']
    raw_id_fields = ['flagged_by', 'reviewed_by']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Content', {
            'fields': ('content_type', 'content_id', 'flagged_by')
        }),
        ('AI Analysis', {
            'fields': ('ai_score', 'ai_categories'),
            'classes': ('collapse',)
        }),
        ('Moderation', {
            'fields': ('status', 'reviewed_by', 'review_notes')
        }),
    )