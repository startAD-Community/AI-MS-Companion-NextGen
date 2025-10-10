/**
 * Voice Recording System with Browser Permissions
 * Handles microphone access, recording, and file upload
 */

class VoiceRecorder {
    constructor() {
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.isRecording = false;
        this.recordingTime = 0;
        this.recordingInterval = null;
        this.audioBlob = null;
        this.audioUrl = null;
        
        this.initializeElements();
        this.bindEvents();
    }
    
    initializeElements() {
        this.recordBtn = document.getElementById('record-btn');
        this.stopBtn = document.getElementById('stop-btn');
        this.playBtn = document.getElementById('play-btn');
        this.voiceTimer = document.getElementById('voice-timer');
        this.voiceRecording = document.getElementById('voice-recording');
        this.audioFileInput = document.getElementById('audio_file');
        this.audioPreview = document.getElementById('audio-preview');
    }
    
    bindEvents() {
        if (this.recordBtn) {
            this.recordBtn.addEventListener('click', () => this.startRecording());
        }
        
        if (this.stopBtn) {
            this.stopBtn.addEventListener('click', () => this.stopRecording());
        }
        
        if (this.playBtn) {
            this.playBtn.addEventListener('click', () => this.playRecording());
        }
    }
    
    async startRecording() {
        try {
            // Request microphone permission
            const stream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    sampleRate: 44100
                } 
            });
            
            // Create MediaRecorder
            this.mediaRecorder = new MediaRecorder(stream, {
                mimeType: 'audio/webm;codecs=opus'
            });
            
            this.audioChunks = [];
            
            // Handle data available
            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    this.audioChunks.push(event.data);
                }
            };
            
            // Handle recording stop
            this.mediaRecorder.onstop = () => {
                this.audioBlob = new Blob(this.audioChunks, { 
                    type: 'audio/webm;codecs=opus' 
                });
                
                // Create audio URL for playback
                this.audioUrl = URL.createObjectURL(this.audioBlob);
                
                // Create file for upload
                const file = new File([this.audioBlob], `recording_${Date.now()}.webm`, { 
                    type: 'audio/webm;codecs=opus' 
                });
                
                // Set file input
                const dataTransfer = new DataTransfer();
                dataTransfer.items.add(file);
                this.audioFileInput.files = dataTransfer.files;
                
                // Show play button
                this.playBtn.style.display = 'inline-block';
                
                // Stop all tracks
                stream.getTracks().forEach(track => track.stop());
                
                // Show success message
                this.showMessage('Recording saved successfully!', 'success');
            };
            
            // Start recording
            this.mediaRecorder.start(1000); // Collect data every second
            this.isRecording = true;
            this.recordingTime = 0;
            
            // Update UI
            this.recordBtn.style.display = 'none';
            this.stopBtn.style.display = 'inline-block';
            this.voiceRecording.classList.add('recording');
            
            // Start timer
            this.recordingInterval = setInterval(() => {
                this.recordingTime++;
                this.updateTimer();
            }, 1000);
            
            // Show recording indicator
            this.showMessage('Recording started... Speak now!', 'info');
            
        } catch (error) {
            console.error('Error accessing microphone:', error);
            this.handleMicrophoneError(error);
        }
    }
    
    stopRecording() {
        if (this.isRecording && this.mediaRecorder) {
            this.mediaRecorder.stop();
            this.isRecording = false;
            
            // Clear timer
            if (this.recordingInterval) {
                clearInterval(this.recordingInterval);
                this.recordingInterval = null;
            }
            
            // Update UI
            this.recordBtn.style.display = 'inline-block';
            this.stopBtn.style.display = 'none';
            this.voiceRecording.classList.remove('recording');
            
            // Show processing message
            this.showMessage('Processing recording...', 'info');
        }
    }
    
    playRecording() {
        if (this.audioUrl) {
            const audio = new Audio(this.audioUrl);
            audio.controls = true;
            audio.style.width = '100%';
            audio.style.marginTop = '1rem';
            
            // Replace or add audio element
            if (this.audioPreview) {
                this.audioPreview.innerHTML = '';
                this.audioPreview.appendChild(audio);
                this.audioPreview.style.display = 'block';
            }
            
            // Play audio
            audio.play().catch(error => {
                console.error('Error playing audio:', error);
                this.showMessage('Error playing recording', 'error');
            });
        }
    }
    
    updateTimer() {
        if (this.voiceTimer) {
            const minutes = Math.floor(this.recordingTime / 60);
            const seconds = this.recordingTime % 60;
            this.voiceTimer.textContent = `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        }
    }
    
    handleMicrophoneError(error) {
        let message = 'Error accessing microphone: ';
        
        switch (error.name) {
            case 'NotAllowedError':
                message += 'Microphone access denied. Please allow microphone access and try again.';
                break;
            case 'NotFoundError':
                message += 'No microphone found. Please connect a microphone and try again.';
                break;
            case 'NotSupportedError':
                message += 'Microphone not supported in this browser.';
                break;
            case 'NotReadableError':
                message += 'Microphone is being used by another application.';
                break;
            default:
                message += error.message;
        }
        
        this.showMessage(message, 'error');
        
        // Show instructions
        this.showMicrophoneInstructions();
    }
    
    showMicrophoneInstructions() {
        const instructions = `
            <div style="background: #fef3c7; border: 1px solid #f59e0b; border-radius: 8px; padding: 1rem; margin-top: 1rem;">
                <h4 style="color: #92400e; margin: 0 0 0.5rem 0;">How to enable microphone access:</h4>
                <ol style="color: #92400e; margin: 0; padding-left: 1.5rem;">
                    <li>Click the microphone icon in your browser's address bar</li>
                    <li>Select "Allow" for microphone access</li>
                    <li>Refresh the page and try again</li>
                </ol>
            </div>
        `;
        
        if (this.voiceRecording) {
            this.voiceRecording.insertAdjacentHTML('beforeend', instructions);
        }
    }
    
    showMessage(message, type = 'info') {
        // Remove existing messages
        const existingMessages = document.querySelectorAll('.voice-message');
        existingMessages.forEach(msg => msg.remove());
        
        // Create new message
        const messageDiv = document.createElement('div');
        messageDiv.className = `voice-message voice-message-${type}`;
        messageDiv.style.cssText = `
            padding: 0.75rem 1rem;
            border-radius: 8px;
            margin-top: 1rem;
            font-weight: 500;
            text-align: center;
        `;
        
        // Set colors based on type
        switch (type) {
            case 'success':
                messageDiv.style.background = '#d1fae5';
                messageDiv.style.color = '#065f46';
                messageDiv.style.border = '1px solid #a7f3d0';
                break;
            case 'error':
                messageDiv.style.background = '#fee2e2';
                messageDiv.style.color = '#991b1b';
                messageDiv.style.border = '1px solid #fca5a5';
                break;
            case 'info':
                messageDiv.style.background = '#dbeafe';
                messageDiv.style.color = '#1e40af';
                messageDiv.style.border = '1px solid #93c5fd';
                break;
        }
        
        messageDiv.textContent = message;
        
        // Add to voice recording container
        if (this.voiceRecording) {
            this.voiceRecording.appendChild(messageDiv);
        }
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (messageDiv.parentNode) {
                messageDiv.remove();
            }
        }, 5000);
    }
    
    // Check if browser supports voice recording
    static isSupported() {
        return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder);
    }
    
    // Initialize voice recording if supported
    static init() {
        if (VoiceRecorder.isSupported()) {
            return new VoiceRecorder();
        } else {
            console.warn('Voice recording not supported in this browser');
            return null;
        }
    }
}

// Auto-initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Check if we're on a page with voice recording
    if (document.getElementById('voice-recording')) {
        const voiceRecorder = VoiceRecorder.init();
        
        if (!voiceRecorder) {
            // Show unsupported message
            const voiceRecording = document.getElementById('voice-recording');
            if (voiceRecording) {
                voiceRecording.innerHTML = `
                    <div style="text-align: center; padding: 2rem; color: #6b7280;">
                        <div style="font-size: 2rem; margin-bottom: 1rem;">🎤</div>
                        <h3 style="color: #374151; margin-bottom: 0.5rem;">Voice Recording Not Supported</h3>
                        <p>Your browser doesn't support voice recording. Please use a modern browser like Chrome, Firefox, or Safari.</p>
                    </div>
                `;
            }
        }
    }
});

// Export for use in other scripts
window.VoiceRecorder = VoiceRecorder;



