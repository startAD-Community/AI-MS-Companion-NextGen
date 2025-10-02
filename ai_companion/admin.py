from django.contrib import admin
from .models import ChatSession, ChatMessage, MotivationalNudge

@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    """Chat session admin for AI companion conversations."""
    list_display = ('user', 'session_id', 'status', 'created_at', 'last_activity')
    list_filter = ('status', 'created_at', 'last_activity')
    search_fields = ('user__username', 'session_id', 'title')
    readonly_fields = ('created_at', 'last_activity', 'session_id')
    
    fieldsets = (
        ('Session Details', {
            'fields': ('user', 'session_id', 'title', 'status')
        }),
        ('Context', {
            'fields': ('context', 'memory_summary', 'message_count'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'last_activity', 'ended_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    """Chat message admin for AI companion messages."""
    list_display = ('session', 'message_type', 'created_at')
    list_filter = ('message_type', 'created_at')
    search_fields = ('session__user__username', 'content')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Message Details', {
            'fields': ('session', 'message_type', 'content')
        }),
        ('Metadata', {
            'fields': ('metadata', 'processing_time'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

@admin.register(MotivationalNudge)
class MotivationalNudgeAdmin(admin.ModelAdmin):
    """Motivational nudge admin for AI-generated motivational messages."""
    list_display = ('user', 'nudge_type', 'created_at')
    list_filter = ('nudge_type', 'created_at')
    search_fields = ('user__username', 'title', 'message')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Nudge Details', {
            'fields': ('user', 'nudge_type', 'title', 'message')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
