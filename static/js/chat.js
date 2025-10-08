/**
 * WebSocket Chat Client for MS Companion
 * Handles real-time messaging with secure token authentication
 */

class ChatClient {
    constructor() {
        this.socket = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        this.isConnected = false;
        
        this.initializeElements();
        this.setupEventListeners();
        this.connect();
    }
    
    initializeElements() {
        this.messagesContainer = document.getElementById('chatMessages');
        this.messageForm = document.getElementById('messageForm');
        this.messageInput = document.getElementById('messageInput');
        this.sendButton = document.getElementById('sendButton');
        this.statusBadge = document.getElementById('statusBadge');
    }
    
    setupEventListeners() {
        // Message form submission
        this.messageForm.addEventListener('submit', (e) => {
            e.preventDefault();
            this.sendMessage();
        });
        
        // Enter key to send message
        this.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // Auto-resize textarea
        this.messageInput.addEventListener('input', () => {
            this.messageInput.style.height = 'auto';
            this.messageInput.style.height = this.messageInput.scrollHeight + 'px';
        });
        
        // Handle page visibility change
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.disconnect();
            } else {
                this.connect();
            }
        });
        
        // Handle window focus/blur
        window.addEventListener('focus', () => this.connect());
        window.addEventListener('blur', () => this.disconnect());
    }
    
    connect() {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            return;
        }
        
        try {
            // Create WebSocket connection (uses session-based authentication)
            this.socket = new WebSocket(CHAT_CONFIG.websocketUrl);
            
            this.socket.onopen = () => {
                console.log('WebSocket connected');
                this.isConnected = true;
                this.reconnectAttempts = 0;
                this.updateConnectionStatus('connected', 'Connected');
                this.scrollToBottom();
            };
            
            this.socket.onmessage = (event) => {
                this.handleMessage(event);
            };
            
            this.socket.onclose = (event) => {
                console.log('WebSocket disconnected:', event.code, event.reason);
                this.isConnected = false;
                this.updateConnectionStatus('disconnected', 'Disconnected');
                
                // Attempt to reconnect if not a normal closure
                if (event.code !== 1000 && this.reconnectAttempts < this.maxReconnectAttempts) {
                    this.scheduleReconnect();
                }
            };
            
            this.socket.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.updateConnectionStatus('error', 'Connection Error');
            };
            
        } catch (error) {
            console.error('Failed to create WebSocket connection:', error);
            this.updateConnectionStatus('error', 'Connection Failed');
        }
    }
    
    disconnect() {
        if (this.socket) {
            this.socket.close(1000, 'User disconnected');
            this.socket = null;
        }
        this.isConnected = false;
        this.updateConnectionStatus('disconnected', 'Disconnected');
    }
    
    scheduleReconnect() {
        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
        
        console.log(`Attempting to reconnect in ${delay}ms (attempt ${this.reconnectAttempts})`);
        this.updateConnectionStatus('reconnecting', `Reconnecting... (${this.reconnectAttempts})`);
        
        setTimeout(() => {
            this.connect();
        }, delay);
    }
    
    sendMessage() {
        const message = this.messageInput.value.trim();
        
        if (!message || !this.isConnected) {
            return;
        }
        
        // Disable input while sending
        this.sendButton.disabled = true;
        this.messageInput.disabled = true;
        
        // Send message via WebSocket
        this.socket.send(JSON.stringify({
            message: message
        }));
        
        // Clear input
        this.messageInput.value = '';
        this.messageInput.style.height = 'auto';
        
        // Re-enable input
        this.sendButton.disabled = false;
        this.messageInput.disabled = false;
        this.messageInput.focus();
    }
    
    handleMessage(event) {
        try {
            const data = JSON.parse(event.data);
            
            if (data.type === 'message') {
                this.displayMessage(data.data);
            }
        } catch (error) {
            console.error('Error parsing WebSocket message:', error);
        }
    }
    
    displayMessage(messageData) {
        const messageElement = this.createMessageElement(messageData);
        this.messagesContainer.appendChild(messageElement);
        this.scrollToBottom();
        
        // Mark message as read if it's from the other user
        if (messageData.sender.id !== CHAT_CONFIG.userId) {
            this.markMessageAsRead(messageData.id);
        }
    }
    
    createMessageElement(messageData) {
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message mb-3';
        
        const isOwnMessage = messageData.sender.id === CHAT_CONFIG.userId;
        messageDiv.classList.add(isOwnMessage ? 'text-end' : 'text-start');
        
        const flexDiv = document.createElement('div');
        flexDiv.className = `d-flex ${isOwnMessage ? 'justify-content-end' : 'justify-content-start'}`;
        
        const bubbleDiv = document.createElement('div');
        bubbleDiv.className = `message-bubble rounded p-3 ${isOwnMessage ? 'bg-primary text-white' : 'bg-light'}`;
        bubbleDiv.style.maxWidth = '70%';
        
        const messageText = document.createElement('div');
        messageText.className = 'message-text';
        messageText.textContent = messageData.message;
        
        const timeDiv = document.createElement('div');
        timeDiv.className = `message-time small mt-1 ${isOwnMessage ? 'text-white-50' : 'text-muted'}`;
        
        const timestamp = new Date(messageData.timestamp);
        timeDiv.textContent = timestamp.toLocaleString();
        
        if (isOwnMessage) {
            const icon = messageData.is_read ? 'fas fa-check-double' : 'fas fa-check';
            timeDiv.innerHTML += ` <i class="${icon} ms-1"></i>`;
        }
        
        bubbleDiv.appendChild(messageText);
        bubbleDiv.appendChild(timeDiv);
        flexDiv.appendChild(bubbleDiv);
        messageDiv.appendChild(flexDiv);
        
        return messageDiv;
    }
    
    markMessageAsRead(messageId) {
        // Send read receipt to server
        fetch(`/api/chat/rooms/${CHAT_CONFIG.roomId}/mark-read/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': CHAT_CONFIG.csrfToken
            }
        }).catch(error => {
            console.error('Error marking message as read:', error);
        });
    }
    
    scrollToBottom() {
        this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }
    
    updateConnectionStatus(status, text) {
        if (!this.statusBadge) return;
        
        const statusClasses = {
            'connecting': 'bg-warning',
            'connected': 'bg-success',
            'disconnected': 'bg-secondary',
            'reconnecting': 'bg-warning',
            'error': 'bg-danger'
        };
        
        const iconClasses = {
            'connecting': 'fas fa-circle',
            'connected': 'fas fa-circle',
            'disconnected': 'fas fa-circle',
            'reconnecting': 'fas fa-sync-alt fa-spin',
            'error': 'fas fa-exclamation-circle'
        };
        
        // Remove all status classes
        Object.values(statusClasses).forEach(cls => {
            this.statusBadge.classList.remove(cls);
        });
        
        // Add current status class
        this.statusBadge.classList.add(statusClasses[status] || 'bg-secondary');
        
        // Update icon and text
        const icon = iconClasses[status] || 'fas fa-circle';
        this.statusBadge.innerHTML = `<i class="${icon} me-1"></i>${text}`;
    }
}

// Initialize chat when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    if (typeof CHAT_CONFIG !== 'undefined') {
        window.chatClient = new ChatClient();
    }
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (window.chatClient) {
        window.chatClient.disconnect();
    }
});

