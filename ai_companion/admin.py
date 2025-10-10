from django.contrib import admin
from .models import (
    ChatSession, ChatMessage, MotivationalNudge, AIContextPreferences,
    PushNotification, PublicAvailability, GroupChatParticipant
)

@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    """Chat session admin for AI companion conversations."""
    list_display = ('user', 'id', 'session_type', 'is_group_chat', 'is_active', 'created_at', 'last_activity')
    list_filter = ('session_type', 'is_group_chat', 'is_active', 'is_crisis_session', 'created_at')
    search_fields = ('user__email', 'user__username', 'title', 'group_name')
    readonly_fields = ('id', 'created_at', 'updated_at', 'last_activity')
    
    fieldsets = (
        ('Session Details', {
            'fields': ('user', 'id', 'title', 'session_type', 'is_group_chat')
        }),
        ('Group Chat', {
            'fields': ('group_name', 'group_description'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_active', 'is_crisis_session')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'last_activity'),
            'classes': ('collapse',)
        }),
    )

@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    """Chat message admin for AI companion messages."""
    list_display = ('session', 'message_type', 'sender', 'created_at')
    list_filter = ('message_type', 'is_edited', 'is_deleted', 'created_at')
    search_fields = ('session__user__email', 'content', 'sender__email')
    readonly_fields = ('id', 'created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Message Details', {
            'fields': ('session', 'message_type', 'content', 'sender')
        }),
        ('AI Metadata', {
            'fields': ('ai_model', 'ai_confidence', 'knowledge_sources', 'web_search_used'),
            'classes': ('collapse',)
        }),
        ('User Feedback', {
            'fields': ('user_rating', 'user_feedback'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_edited', 'edited_at', 'is_deleted', 'deleted_at'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(MotivationalNudge)
class MotivationalNudgeAdmin(admin.ModelAdmin):
    """Motivational nudge admin for AI-generated motivational messages."""
    list_display = ('user', 'nudge_type', 'title', 'scheduled_for', 'is_sent', 'created_at')
    list_filter = ('nudge_type', 'is_sent', 'is_dismissed', 'created_at')
    search_fields = ('user__email', 'title', 'message')
    readonly_fields = ('id', 'created_at', 'updated_at')
    
    fieldsets = (
        ('Nudge Details', {
            'fields': ('user', 'nudge_type', 'title', 'message')
        }),
        ('Scheduling', {
            'fields': ('scheduled_for', 'is_sent', 'sent_at')
        }),
        ('User Interaction', {
            'fields': ('is_dismissed', 'dismissed_at', 'user_response'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(AIContextPreferences)
class AIContextPreferencesAdmin(admin.ModelAdmin):
    """AI context preferences admin."""
    list_display = ('user', 'journal_access_enabled', 'symptoms_access_enabled', 'medications_access_enabled', 'profile_access_enabled')
    list_filter = ('journal_access_enabled', 'symptoms_access_enabled', 'medications_access_enabled', 'profile_access_enabled')
    search_fields = ('user__email',)
    readonly_fields = ('id', 'created_at', 'last_updated')

@admin.register(PushNotification)
class PushNotificationAdmin(admin.ModelAdmin):
    """Push notification admin."""
    list_display = ('user', 'notification_type', 'priority', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'priority', 'is_read', 'is_dismissed', 'created_at')
    search_fields = ('user__email', 'title', 'message')
    readonly_fields = ('id', 'created_at')

@admin.register(PublicAvailability)
class PublicAvailabilityAdmin(admin.ModelAdmin):
    """Public availability admin."""
    list_display = ('user', 'is_publicly_available', 'status', 'display_name', 'last_seen')
    list_filter = ('is_publicly_available', 'status', 'allow_direct_messages', 'allow_group_invites')
    search_fields = ('user__email', 'display_name', 'bio')
    readonly_fields = ('id', 'created_at', 'updated_at', 'last_seen')

@admin.register(GroupChatParticipant)
class GroupChatParticipantAdmin(admin.ModelAdmin):
    """Group chat participant admin."""
    list_display = ('user', 'session', 'role', 'joined_at', 'last_seen')
    list_filter = ('role', 'can_send_messages', 'can_add_participants', 'joined_at')
    search_fields = ('user__email', 'session__group_name')
    readonly_fields = ('id', 'joined_at', 'last_seen')
