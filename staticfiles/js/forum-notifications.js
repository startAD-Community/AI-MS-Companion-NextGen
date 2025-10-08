/**
 * Forum Notifications JavaScript
 * Handles real-time notification polling and display
 */

class ForumNotifications {
    constructor() {
        this.pollInterval = 30000; // 30 seconds
        this.isPolling = false;
        this.badgeElement = document.getElementById('forum-notif-badge');
        this.init();
    }

    init() {
        // Start polling for notifications
        this.startPolling();
        
        // Set up notification click handlers
        this.setupClickHandlers();
    }

    startPolling() {
        if (this.isPolling) return;
        
        this.isPolling = true;
        this.pollNotifications();
        
        // Set up interval
        setInterval(() => {
            this.pollNotifications();
        }, this.pollInterval);
    }

    async pollNotifications() {
        try {
            const response = await fetch('/forum/notifications/unread-count/');
            const data = await response.json();
            
            if (data.count > 0) {
                this.updateBadge(data.count);
            } else {
                this.hideBadge();
            }
        } catch (error) {
            console.error('Error polling notifications:', error);
        }
    }

    updateBadge(count) {
        if (this.badgeElement) {
            this.badgeElement.textContent = count;
            this.badgeElement.style.display = 'inline-block';
            this.badgeElement.classList.add('badge', 'bg-danger');
        }
    }

    hideBadge() {
        if (this.badgeElement) {
            this.badgeElement.style.display = 'none';
        }
    }

    setupClickHandlers() {
        // Handle notification badge clicks
        if (this.badgeElement) {
            this.badgeElement.addEventListener('click', (e) => {
                e.preventDefault();
                window.location.href = '/forum/notifications/';
            });
        }
    }

    // Mark notification as read
    async markAsRead(notificationId) {
        try {
            const response = await fetch(`/forum/notifications/${notificationId}/read/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken()
                }
            });
            
            if (response.ok) {
                // Update UI to show as read
                const notificationElement = document.querySelector(`[data-notification-id="${notificationId}"]`);
                if (notificationElement) {
                    notificationElement.classList.remove('bg-light', 'border-primary');
                }
            }
        } catch (error) {
            console.error('Error marking notification as read:', error);
        }
    }

    // Mark all notifications as read
    async markAllAsRead() {
        try {
            const response = await fetch('/forum/notifications/mark-all-read/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken()
                }
            });
            
            if (response.ok) {
                // Hide badge and update UI
                this.hideBadge();
                location.reload();
            }
        } catch (error) {
            console.error('Error marking all notifications as read:', error);
        }
    }

    getCSRFToken() {
        const token = document.querySelector('[name=csrfmiddlewaretoken]');
        return token ? token.value : '';
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    new ForumNotifications();
});

// Export for use in other scripts
window.ForumNotifications = ForumNotifications;
