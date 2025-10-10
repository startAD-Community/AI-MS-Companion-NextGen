/**
 * AI Chat JavaScript Module
 * 
 * Handles @-mention autocomplete, streaming responses, and citation rendering
 * for the MS Companion AI chat interface.
 */

class AIChat {
    constructor() {
        this.chatForm = document.getElementById('chatForm');
        this.messageInput = document.getElementById('messageInput');
        this.chatMessages = document.getElementById('chatMessages');
        this.typingIndicator = document.getElementById('typingIndicator');
        this.sendBtn = document.getElementById('sendBtn');
        this.mentionDropdown = document.getElementById('mentionDropdown');
        
        this.mentionStart = -1;
        this.currentMention = '';
        this.isStreaming = false;
        
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.setupMentionAutocomplete();
        this.autoFocus();
        this.scrollToBottom();
    }
    
    setupEventListeners() {
        // Form submission
        this.chatForm.addEventListener('submit', (e) => this.handleFormSubmit(e));
        
        // Quick action buttons
        document.querySelectorAll('.quick-action-btn, .recent-topic').forEach(button => {
            button.addEventListener('click', (e) => this.handleQuickAction(e));
        });
        
        // Keyboard shortcuts
        this.messageInput.addEventListener('keydown', (e) => this.handleKeyDown(e));
        
        // Click outside to hide dropdown
        document.addEventListener('click', (e) => this.handleOutsideClick(e));
    }
    
    setupMentionAutocomplete() {
        // Handle mention input
        this.messageInput.addEventListener('input', (e) => this.handleMentionInput(e));
        
        // Handle mention selection
        document.querySelectorAll('.mention-option').forEach(option => {
            option.addEventListener('click', (e) => this.handleMentionSelection(e));
        });
    }
    
    handleFormSubmit(e) {
        e.preventDefault();
        
        const message = this.messageInput.value.trim();
        if (!message || this.isStreaming) return;
        
        // Add user message
        this.addMessage(message, true);
        
        // Clear input and disable send button
        this.messageInput.value = '';
        this.sendBtn.disabled = true;
        
        // Show typing indicator
        this.showTyping();
        
        // Send message to server
        this.sendMessage(message);
    }
    
    async sendMessage(message) {
        try {
            const response = await fetch('/ai_companion/send_message/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
                },
                body: JSON.stringify({ message: message })
            });
            
            const data = await response.json();
            
            this.hideTyping();
            this.sendBtn.disabled = false;
            
            if (data.success) {
                this.addMessage(data.response, false, data);
            } else {
                this.addMessage('Sorry, I encountered an error. Please try again.', false);
            }
        } catch (error) {
            this.hideTyping();
            this.sendBtn.disabled = false;
            this.addMessage('Sorry, I encountered an error. Please try again.', false);
            console.error('Error:', error);
        }
    }
    
    handleQuickAction(e) {
        e.preventDefault();
        const message = e.target.getAttribute('data-message');
        if (message) {
            this.messageInput.value = message;
            this.messageInput.focus();
        }
    }
    
    handleKeyDown(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            this.chatForm.dispatchEvent(new Event('submit'));
        } else if (this.mentionDropdown.style.display === 'block') {
            this.handleMentionNavigation(e);
        }
    }
    
    handleMentionNavigation(e) {
        const options = document.querySelectorAll('.mention-option');
        let activeIndex = -1;
        
        // Find currently active option
        options.forEach((option, index) => {
            if (option.classList.contains('active')) {
                activeIndex = index;
            }
        });
        
        if (e.key === 'ArrowDown') {
            e.preventDefault();
            activeIndex = Math.min(activeIndex + 1, options.length - 1);
            options.forEach(option => option.classList.remove('active'));
            options[activeIndex].classList.add('active');
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            activeIndex = Math.max(activeIndex - 1, 0);
            options.forEach(option => option.classList.remove('active'));
            options[activeIndex].classList.add('active');
        } else if (e.key === 'Enter' && activeIndex >= 0) {
            e.preventDefault();
            options[activeIndex].click();
        } else if (e.key === 'Escape') {
            this.hideMentionDropdown();
        }
    }
    
    handleMentionInput(e) {
        const value = e.target.value;
        const cursorPos = e.target.selectionStart;
        
        // Find @ symbol before cursor
        const beforeCursor = value.substring(0, cursorPos);
        const atIndex = beforeCursor.lastIndexOf('@');
        
        if (atIndex !== -1) {
            const afterAt = beforeCursor.substring(atIndex + 1);
            if (afterAt.length === 0 || !afterAt.includes(' ')) {
                this.mentionStart = atIndex;
                this.currentMention = afterAt;
                this.showMentionDropdown();
                return;
            }
        }
        
        this.hideMentionDropdown();
    }
    
    handleMentionSelection(e) {
        const mention = e.target.getAttribute('data-mention');
        const value = this.messageInput.value;
        const beforeMention = value.substring(0, this.mentionStart);
        const afterMention = value.substring(this.mentionStart + this.currentMention.length + 1);
        
        this.messageInput.value = beforeMention + mention + ' ' + afterMention;
        this.hideMentionDropdown();
        this.messageInput.focus();
    }
    
    handleOutsideClick(e) {
        if (!this.mentionDropdown.contains(e.target) && e.target !== this.messageInput) {
            this.hideMentionDropdown();
        }
    }
    
    showMentionDropdown() {
        this.mentionDropdown.style.display = 'block';
    }
    
    hideMentionDropdown() {
        this.mentionDropdown.style.display = 'none';
        this.mentionStart = -1;
        this.currentMention = '';
    }
    
    addMessage(content, isUser = true, metadata = {}) {
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message';
        
        const time = new Date().toLocaleTimeString('en-US', { 
            hour: '2-digit', 
            minute: '2-digit',
            hour12: false 
        });
        
        if (isUser) {
            messageDiv.innerHTML = `
                <div class="user-message">
                    <div class="d-flex justify-content-between align-items-start">
                        <div class="flex-grow-1">${this.escapeHtml(content)}</div>
                        <small class="ms-2 opacity-75">${time}</small>
                    </div>
                </div>
            `;
        } else {
            // Add data chips for referenced content
            let dataChips = '';
            if (metadata.referenced_data) {
                dataChips = this.renderDataChips(metadata.referenced_data);
            }
            
            // Add citations
            let citations = '';
            if (metadata.sources && metadata.sources.length > 0) {
                citations = this.renderCitations(metadata.sources);
            }
            
            messageDiv.innerHTML = `
                <div class="ai-message">
                    <div class="d-flex justify-content-between align-items-start">
                        <div class="flex-grow-1">
                            <div class="d-flex align-items-center mb-2">
                                <i class="fas fa-robot me-2 text-success"></i>
                                <strong>AI Companion</strong>
                                ${metadata.web_search_used ? '<span class="badge bg-info ms-2">Web Search</span>' : ''}
                            </div>
                            ${dataChips}
                            ${this.formatMessage(content)}
                            ${citations}
                        </div>
                        <div class="ms-2">
                            <small class="text-muted">${time}</small>
                            <div class="mt-1">
                                <button class="btn btn-sm btn-outline-success" onclick="this.parentElement.parentElement.parentElement.querySelector('.rating-buttons').style.display='block'; this.style.display='none'">
                                    <i class="fas fa-thumbs-up"></i>
                                </button>
                            </div>
                            <div class="rating-buttons" style="display: none;">
                                <button class="btn btn-sm btn-success me-1" onclick="this.parentElement.parentElement.parentElement.querySelector('.rating-buttons').style.display='none'; this.parentElement.parentElement.parentElement.querySelector('.btn-outline-success').style.display='inline-block'">
                                    <i class="fas fa-thumbs-up"></i> Helpful
                                </button>
                                <button class="btn btn-sm btn-outline-secondary" onclick="this.parentElement.parentElement.parentElement.querySelector('.rating-buttons').style.display='none'; this.parentElement.parentElement.parentElement.querySelector('.btn-outline-success').style.display='inline-block'">
                                    <i class="fas fa-thumbs-down"></i> Not Helpful
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }
        
        this.chatMessages.appendChild(messageDiv);
        this.scrollToBottom();
    }
    
    renderDataChips(referencedData) {
        let chips = '<div class="mb-2">';
        
        if (referencedData.journal_entry) {
            chips += '<span class="data-chip"><i class="fas fa-book"></i>Journal Entry</span>';
        }
        if (referencedData.symptom_entry) {
            chips += '<span class="data-chip"><i class="fas fa-heartbeat"></i>Symptom Data</span>';
        }
        if (referencedData.medication_info) {
            chips += '<span class="data-chip"><i class="fas fa-pills"></i>Medication Info</span>';
        }
        if (referencedData.user_profile) {
            chips += '<span class="data-chip"><i class="fas fa-user"></i>Profile Data</span>';
        }
        
        chips += '</div>';
        return chips;
    }
    
    renderCitations(sources) {
        if (!sources || sources.length === 0) return '';
        
        let citations = '<div class="citations mt-3">';
        citations += '<div class="citation-header"><i class="fas fa-quote-left me-1"></i>Sources:</div>';
        
        sources.forEach((source, index) => {
            citations += `
                <div class="citation">
                    <div class="citation-source">
                        ${index + 1}. ${source.title || 'Source'} 
                        ${source.url ? `<a href="${source.url}" target="_blank" class="ms-2"><i class="fas fa-external-link-alt"></i></a>` : ''}
                    </div>
                </div>
            `;
        });
        
        citations += '</div>';
        return citations;
    }
    
    formatMessage(content) {
        // Convert markdown-like formatting to HTML
        return content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>')
            .replace(/`(.*?)`/g, '<code>$1</code>');
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    showTyping() {
        this.typingIndicator.style.display = 'block';
        this.scrollToBottom();
    }
    
    hideTyping() {
        this.typingIndicator.style.display = 'none';
    }
    
    scrollToBottom() {
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }
    
    autoFocus() {
        this.messageInput.focus();
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    new AIChat();
});

// Export for potential module usage
if (typeof module !== 'undefined' && module.exports) {
    module.exports = AIChat;
}
