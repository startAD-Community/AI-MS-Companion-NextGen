/**
 * Clinician Appointment Management JavaScript
 * Handles calendar interactions, appointment management, and real-time updates
 */

class ClinicianAppointmentManager {
    constructor() {
        this.calendar = null;
        this.refreshInterval = null;
        this.init();
    }

    init() {
        this.initializeCalendar();
        this.setupEventListeners();
        this.startAutoRefresh();
    }

    initializeCalendar() {
        const calendarEl = document.getElementById('calendar');
        if (!calendarEl) return;

        this.calendar = new FullCalendar.Calendar(calendarEl, {
            initialView: 'dayGridMonth',
            headerToolbar: {
                left: 'prev,next today',
                center: 'title',
                right: 'dayGridMonth,timeGridWeek,timeGridDay'
            },
            events: (info, successCallback, failureCallback) => {
                this.fetchAppointments(info, successCallback, failureCallback);
            },
            eventClick: (info) => {
                this.showAppointmentDetails(info.event.id);
            },
            dateClick: (info) => {
                this.createAppointmentOnDate(info.dateStr);
            },
            eventDidMount: (info) => {
                this.styleAppointmentEvent(info);
            },
            eventDrop: (info) => {
                this.handleAppointmentReschedule(info);
            },
            eventResize: (info) => {
                this.handleAppointmentResize(info);
            },
            selectable: true,
            selectMirror: true,
            select: (info) => {
                this.createAppointmentInRange(info);
            }
        });

        this.calendar.render();
    }

    setupEventListeners() {
        // View toggle buttons
        const calendarViewBtn = document.getElementById('calendarViewBtn');
        const listViewBtn = document.getElementById('listViewBtn');
        
        if (calendarViewBtn) {
            calendarViewBtn.addEventListener('click', () => this.showCalendarView());
        }
        
        if (listViewBtn) {
            listViewBtn.addEventListener('click', () => this.showListView());
        }

        // Refresh button
        const refreshBtn = document.querySelector('[onclick="refreshCalendar()"]');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => this.refreshCalendar());
        }

        // Today button
        const todayBtn = document.querySelector('[onclick="showToday()"]');
        if (todayBtn) {
            todayBtn.addEventListener('click', () => this.showToday());
        }

        // Appointment action buttons
        this.setupAppointmentActions();
    }

    setupAppointmentActions() {
        // Confirm appointment buttons
        document.querySelectorAll('[onclick^="confirmAppointment"]').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                const appointmentId = btn.getAttribute('onclick').match(/'([^']+)'/)[1];
                this.confirmAppointment(appointmentId);
            });
        });

        // Cancel appointment buttons
        document.querySelectorAll('[onclick^="cancelAppointment"]').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                const appointmentId = btn.getAttribute('onclick').match(/'([^']+)'/)[1];
                this.cancelAppointment(appointmentId);
            });
        });
    }

    async fetchAppointments(info, successCallback, failureCallback) {
        try {
            const response = await fetch(`/clinician/schedule/api/events/?start=${info.startStr}&end=${info.endStr}`);
            const data = await response.json();
            successCallback(data);
        } catch (error) {
            console.error('Error fetching appointments:', error);
            failureCallback(error);
        }
    }

    showAppointmentDetails(appointmentId) {
        window.location.href = `/clinician/schedule/${appointmentId}/`;
    }

    createAppointmentOnDate(dateStr) {
        window.location.href = `/clinician/schedule/create/?date=${dateStr}`;
    }

    createAppointmentInRange(selectInfo) {
        const start = selectInfo.startStr;
        const end = selectInfo.endStr;
        window.location.href = `/clinician/schedule/create/?start=${start}&end=${end}`;
    }

    styleAppointmentEvent(info) {
        const appointmentType = info.event.extendedProps.appointment_type;
        const status = info.event.extendedProps.status;
        
        // Add custom styling based on appointment type and status
        if (status === 'cancelled') {
            info.el.style.opacity = '0.5';
            info.el.style.textDecoration = 'line-through';
        }
        
        // Add appointment type icon
        const icon = this.getAppointmentTypeIcon(appointmentType);
        if (icon) {
            const titleEl = info.el.querySelector('.fc-event-title');
            if (titleEl) {
                titleEl.innerHTML = `${icon} ${titleEl.textContent}`;
            }
        }
    }

    getAppointmentTypeIcon(type) {
        const icons = {
            'medical': '<i class="fas fa-stethoscope"></i>',
            'therapy': '<i class="fas fa-brain"></i>',
            'emergency': '<i class="fas fa-ambulance"></i>',
            'home_care': '<i class="fas fa-home"></i>',
            'consultation': '<i class="fas fa-comments"></i>',
            'checkup': '<i class="fas fa-heartbeat"></i>',
            'transport': '<i class="fas fa-car"></i>',
            'other': '<i class="fas fa-calendar"></i>'
        };
        return icons[type] || icons['other'];
    }

    handleAppointmentReschedule(info) {
        const appointmentId = info.event.id;
        const newStart = info.event.start;
        const newEnd = info.event.end;
        
        if (confirm('Reschedule this appointment?')) {
            this.updateAppointmentTime(appointmentId, newStart, newEnd);
        } else {
            info.revert();
        }
    }

    handleAppointmentResize(info) {
        const appointmentId = info.event.id;
        const newStart = info.event.start;
        const newEnd = info.event.end;
        
        if (confirm('Update appointment duration?')) {
            this.updateAppointmentTime(appointmentId, newStart, newEnd);
        } else {
            info.revert();
        }
    }

    async updateAppointmentTime(appointmentId, startTime, endTime) {
        try {
            const response = await fetch(`/clinician/schedule/${appointmentId}/update-time/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken(),
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    start_time: startTime.toISOString(),
                    end_time: endTime.toISOString()
                })
            });

            const data = await response.json();
            if (data.success) {
                this.showNotification('Appointment updated successfully', 'success');
            } else {
                this.showNotification('Failed to update appointment', 'error');
            }
        } catch (error) {
            console.error('Error updating appointment:', error);
            this.showNotification('Failed to update appointment', 'error');
        }
    }

    showCalendarView() {
        document.getElementById('calendarView').classList.remove('d-none');
        document.getElementById('listView').classList.add('d-none');
        document.getElementById('calendarViewBtn').classList.add('active');
        document.getElementById('listViewBtn').classList.remove('active');
        
        if (this.calendar) {
            this.calendar.render();
        }
    }

    showListView() {
        document.getElementById('calendarView').classList.add('d-none');
        document.getElementById('listView').classList.remove('d-none');
        document.getElementById('calendarViewBtn').classList.remove('active');
        document.getElementById('listViewBtn').classList.add('active');
    }

    refreshCalendar() {
        if (this.calendar) {
            this.calendar.refetchEvents();
        }
        this.showNotification('Calendar refreshed', 'info');
    }

    showToday() {
        if (this.calendar) {
            this.calendar.today();
        }
    }

    async confirmAppointment(appointmentId) {
        if (confirm('Confirm this appointment?')) {
            try {
                const response = await fetch(`/clinician/schedule/${appointmentId}/confirm/`, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': this.getCSRFToken(),
                        'Content-Type': 'application/json',
                    },
                });

                const data = await response.json();
                if (data.success) {
                    this.showNotification('Appointment confirmed successfully', 'success');
                    location.reload();
                } else {
                    this.showNotification('Failed to confirm appointment', 'error');
                }
            } catch (error) {
                console.error('Error confirming appointment:', error);
                this.showNotification('Failed to confirm appointment', 'error');
            }
        }
    }

    async cancelAppointment(appointmentId) {
        const reason = prompt('Please provide a reason for cancellation (optional):');
        
        if (reason !== null) {
            try {
                const response = await fetch(`/clinician/schedule/${appointmentId}/cancel/`, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': this.getCSRFToken(),
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ reason: reason })
                });

                const data = await response.json();
                if (data.success) {
                    this.showNotification('Appointment cancelled successfully', 'success');
                    location.reload();
                } else {
                    this.showNotification('Failed to cancel appointment', 'error');
                }
            } catch (error) {
                console.error('Error cancelling appointment:', error);
                this.showNotification('Failed to cancel appointment', 'error');
            }
        }
    }

    startAutoRefresh() {
        // Refresh calendar every 5 minutes
        this.refreshInterval = setInterval(() => {
            this.refreshCalendar();
        }, 300000);
    }

    stopAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
    }

    getCSRFToken() {
        const token = document.querySelector('[name=csrfmiddlewaretoken]');
        return token ? token.value : '';
    }

    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show position-fixed`;
        notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.body.appendChild(notification);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, 5000);
    }

    // Public methods for global access
    static getInstance() {
        if (!window.clinicianAppointmentManager) {
            window.clinicianAppointmentManager = new ClinicianAppointmentManager();
        }
        return window.clinicianAppointmentManager;
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Only initialize on appointment-related pages
    if (document.getElementById('calendar') || document.querySelector('[data-appointment-manager]')) {
        ClinicianAppointmentManager.getInstance();
    }
});

// Global functions for backward compatibility
function refreshCalendar() {
    const manager = ClinicianAppointmentManager.getInstance();
    manager.refreshCalendar();
}

function showToday() {
    const manager = ClinicianAppointmentManager.getInstance();
    manager.showToday();
}

function showCalendarView() {
    const manager = ClinicianAppointmentManager.getInstance();
    manager.showCalendarView();
}

function showListView() {
    const manager = ClinicianAppointmentManager.getInstance();
    manager.showListView();
}

function showAppointmentDetails(appointmentId) {
    const manager = ClinicianAppointmentManager.getInstance();
    manager.showAppointmentDetails(appointmentId);
}

function confirmAppointment(appointmentId) {
    const manager = ClinicianAppointmentManager.getInstance();
    manager.confirmAppointment(appointmentId);
}

function cancelAppointment(appointmentId) {
    const manager = ClinicianAppointmentManager.getInstance();
    manager.cancelAppointment(appointmentId);
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ClinicianAppointmentManager;
}
