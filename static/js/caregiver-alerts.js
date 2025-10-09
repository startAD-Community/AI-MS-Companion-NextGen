/**
 * Caregiver Alert System JavaScript
 * 
 * Handles real-time alert badge updates, notification toasts,
 * and alert management functionality for caregivers.
 */

class CaregiverAlertSystem {
    constructor() {
        this.pollInterval = 30000; // 30 seconds
        this.toastContainer = null;
        this.isPolling = false;
        this.lastAlertCount = 0;
        
        this.init();
    }

    init() {
        this.createToastContainer();
        this.startPolling();
        this.bindEvents();
        
        // Initial badge update
        this.updateAlertBadges();
    }

    createToastContainer() {
        // Create toast container if it doesn't exist
        if (!document.getElementById('toast-container')) {
            this.toastContainer = document.createElement('div');
            this.toastContainer.id = 'toast-container';
            this.toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
            this.toastContainer.style.zIndex = '9999';
            document.body.appendChild(this.toastContainer);
        } else {
            this.toastContainer = document.getElementById('toast-container');
        }
    }

    startPolling() {
        if (this.isPolling) return;
        
        this.isPolling = true;
        this.pollIntervalId = setInterval(() => {
            this.updateAlertBadges();
        }, this.pollInterval);
    }

    stopPolling() {
        if (this.pollIntervalId) {
            clearInterval(this.pollIntervalId);
            this.isPolling = false;
        }
    }

    bindEvents() {
        // Listen for visibility change to pause/resume polling
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.stopPolling();
            } else {
                this.startPolling();
            }
        });

        // Listen for page unload to clean up
        window.addEventListener('beforeunload', () => {
            this.stopPolling();
        });
    }

    async updateAlertBadges() {
        try {
            const response = await fetch('/caregiver/alerts/unread-count/', {
                method: 'GET',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                },
                cache: 'no-cache'
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            this.updateBadgeElements(data.unread_count, data.urgent_count);
            
            // Show toast for new urgent alerts
            if (data.urgent_count > this.lastAlertCount && this.lastAlertCount > 0) {
                this.showUrgentAlertToast(data.urgent_count);
            }
            
            this.lastAlertCount = data.urgent_count;
            
        } catch (error) {
            console.error('Error updating alert badges:', error);
            // Don't show error to user for background polling
        }
    }

    updateBadgeElements(unreadCount, urgentCount) {
        // Update all alert badge elements
        const badgeElements = document.querySelectorAll('.alert-badge, #sidebarAlertBadge, #unreadCount');
        badgeElements.forEach(badge => {
            if (badge.id === 'unreadCount') {
                // This is for chat messages, not alerts
                return;
            }
            
            badge.textContent = unreadCount;
            badge.style.display = unreadCount > 0 ? 'inline-flex' : 'none';
            
            // Add urgent styling for urgent alerts
            if (urgentCount > 0) {
                badge.classList.add('bg-danger');
                badge.classList.remove('bg-primary');
            } else {
                badge.classList.add('bg-primary');
                badge.classList.remove('bg-danger');
            }
        });

        // Update page title if there are unread alerts
        this.updatePageTitle(unreadCount);
    }

    updatePageTitle(unreadCount) {
        const baseTitle = document.title.replace(/^\(\d+\)\s*/, '');
        if (unreadCount > 0) {
            document.title = `(${unreadCount}) ${baseTitle}`;
        } else {
            document.title = baseTitle;
        }
    }

    showUrgentAlertToast(urgentCount) {
        const toastId = `urgent-alert-${Date.now()}`;
        const toastHtml = `
            <div id="${toastId}" class="toast show" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="toast-header bg-danger text-white">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    <strong class="me-auto">Urgent Alert</strong>
                    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
                <div class="toast-body">
                    <strong>${urgentCount} urgent alert${urgentCount > 1 ? 's' : ''} require${urgentCount > 1 ? '' : 's'} immediate attention.</strong>
                    <div class="mt-2">
                        <a href="/caregiver/alerts/" class="btn btn-sm btn-outline-light me-2">View Alerts</a>
                        <button type="button" class="btn btn-sm btn-light" data-bs-dismiss="toast">Dismiss</button>
                    </div>
                </div>
            </div>
        `;

        this.toastContainer.insertAdjacentHTML('beforeend', toastHtml);
        
        // Auto-remove toast after 10 seconds
        setTimeout(() => {
            const toast = document.getElementById(toastId);
            if (toast) {
                toast.remove();
            }
        }, 10000);
    }

    async markAlertAsRead(alertId) {
        try {
            const response = await fetch(`/caregiver/alerts/${alertId}/read/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Content-Type': 'application/json',
                },
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            if (data.success) {
                // Update badge count immediately
                this.updateAlertBadges();
                return true;
            } else {
                throw new Error(data.error || 'Failed to mark alert as read');
            }
        } catch (error) {
            console.error('Error marking alert as read:', error);
            this.showErrorToast('Failed to mark alert as read');
            return false;
        }
    }

    async markAllAlertsAsRead() {
        try {
            const response = await fetch('/caregiver/alerts/mark-all-read/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Content-Type': 'application/json',
                },
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            if (data.success) {
                // Update badge count immediately
                this.updateAlertBadges();
                this.showSuccessToast(`Marked ${data.updated_count} alerts as read`);
                return true;
            } else {
                throw new Error(data.error || 'Failed to mark all alerts as read');
            }
        } catch (error) {
            console.error('Error marking all alerts as read:', error);
            this.showErrorToast('Failed to mark all alerts as read');
            return false;
        }
    }

    showSuccessToast(message) {
        this.showToast(message, 'success');
    }

    showErrorToast(message) {
        this.showToast(message, 'danger');
    }

    showToast(message, type = 'info') {
        const toastId = `toast-${Date.now()}`;
        const bgClass = type === 'success' ? 'bg-success' : type === 'danger' ? 'bg-danger' : 'bg-info';
        const iconClass = type === 'success' ? 'fa-check-circle' : type === 'danger' ? 'fa-exclamation-circle' : 'fa-info-circle';
        
        const toastHtml = `
            <div id="${toastId}" class="toast show" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="toast-header ${bgClass} text-white">
                    <i class="fas ${iconClass} me-2"></i>
                    <strong class="me-auto">${type.charAt(0).toUpperCase() + type.slice(1)}</strong>
                    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
                <div class="toast-body">
                    ${message}
                </div>
            </div>
        `;

        this.toastContainer.insertAdjacentHTML('beforeend', toastHtml);
        
        // Auto-remove toast after 5 seconds
        setTimeout(() => {
            const toast = document.getElementById(toastId);
            if (toast) {
                toast.remove();
            }
        }, 5000);
    }

    getCSRFToken() {
        const token = document.querySelector('[name=csrfmiddlewaretoken]');
        return token ? token.value : '';
    }

    // Public methods for use in templates
    static markAsRead(alertId) {
        if (window.caregiverAlertSystem) {
            return window.caregiverAlertSystem.markAlertAsRead(alertId);
        }
        return Promise.resolve(false);
    }

    static markAllRead() {
        if (window.caregiverAlertSystem) {
            return window.caregiverAlertSystem.markAllAlertsAsRead();
        }
        return Promise.resolve(false);
    }

    static refresh() {
        if (window.caregiverAlertSystem) {
            return window.caregiverAlertSystem.updateAlertBadges();
        }
        return Promise.resolve();
    }
}

// Global functions for template compatibility
function markAsRead(alertId) {
    return CaregiverAlertSystem.markAsRead(alertId);
}

function markAllRead() {
    if (confirm('Mark all alerts as read?')) {
        return CaregiverAlertSystem.markAllRead();
    }
    return Promise.resolve(false);
}

function refreshAlerts() {
    return CaregiverAlertSystem.refresh();
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    // Only initialize for caregiver users
    if (document.body.classList.contains('caregiver-dashboard') || 
        window.location.pathname.includes('/caregiver/')) {
        window.caregiverAlertSystem = new CaregiverAlertSystem();
    }
});

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CaregiverAlertSystem;
}
