/**
 * HODOS Marketing Chatbot Widget
 * Embeddable chat widget for customer support
 */

(function() {
    'use strict';

    // Widget configuration
    const WIDGET_CONFIG = {
        apiUrl: window.HODOS_API_URL || '/api/v1',
        wsUrl: window.HODOS_WS_URL || 'ws://localhost:8000/api/v1',
        position: 'bottom-right',
        theme: 'light',
        language: 'en',
        autoOpen: false,
        enableSound: true,
        persistSession: true
    };

    // Widget styles
    const WIDGET_STYLES = `
        .hodos-chatbot-widget {
            position: fixed;
            bottom: 20px;
            right: 20px;
            z-index: 9999;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }

        .hodos-chatbot-button {
            width: 60px;
            height: 60px;
            border-radius: 50%;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border: none;
            cursor: pointer;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
            display: flex;
            align-items: center;
            justify-content: center;
            transition: transform 0.3s ease;
        }

        .hodos-chatbot-button:hover {
            transform: scale(1.1);
        }

        .hodos-chatbot-button svg {
            width: 30px;
            height: 30px;
            fill: white;
        }

        .hodos-chatbot-container {
            position: absolute;
            bottom: 80px;
            right: 0;
            width: 380px;
            height: 600px;
            background: white;
            border-radius: 16px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
            display: none;
            flex-direction: column;
            overflow: hidden;
        }

        .hodos-chatbot-container.open {
            display: flex;
            animation: slideUp 0.3s ease;
        }

        @keyframes slideUp {
            from {
                opacity: 0;
                transform: translateY(20px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .hodos-chatbot-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .hodos-chatbot-header h3 {
            margin: 0;
            font-size: 18px;
            font-weight: 600;
        }

        .hodos-chatbot-header button {
            background: none;
            border: none;
            color: white;
            cursor: pointer;
            padding: 5px;
        }

        .hodos-chatbot-messages {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
            background: #f7fafc;
        }

        .hodos-message {
            margin-bottom: 16px;
            animation: fadeIn 0.3s ease;
        }

        @keyframes fadeIn {
            from {
                opacity: 0;
                transform: translateY(10px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .hodos-message.user {
            text-align: right;
        }

        .hodos-message-bubble {
            display: inline-block;
            max-width: 70%;
            padding: 12px 16px;
            border-radius: 18px;
            font-size: 14px;
            line-height: 1.4;
        }

        .hodos-message.user .hodos-message-bubble {
            background: #667eea;
            color: white;
            border-bottom-right-radius: 4px;
        }

        .hodos-message.bot .hodos-message-bubble {
            background: white;
            color: #2d3748;
            border: 1px solid #e2e8f0;
            border-bottom-left-radius: 4px;
        }

        .hodos-message-time {
            font-size: 11px;
            color: #a0aec0;
            margin-top: 4px;
        }

        .hodos-typing-indicator {
            display: none;
            padding: 12px 16px;
            background: white;
            border: 1px solid #e2e8f0;
            border-radius: 18px;
            border-bottom-left-radius: 4px;
            width: fit-content;
        }

        .hodos-typing-indicator.show {
            display: inline-block;
        }

        .hodos-typing-indicator span {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #a0aec0;
            margin: 0 2px;
            animation: typing 1.4s infinite;
        }

        .hodos-typing-indicator span:nth-child(2) {
            animation-delay: 0.2s;
        }

        .hodos-typing-indicator span:nth-child(3) {
            animation-delay: 0.4s;
        }

        @keyframes typing {
            0%, 60%, 100% {
                transform: translateY(0);
            }
            30% {
                transform: translateY(-10px);
            }
        }

        .hodos-suggestions {
            padding: 10px 20px;
            border-top: 1px solid #e2e8f0;
            display: flex;
            gap: 8px;
            overflow-x: auto;
        }

        .hodos-suggestion {
            background: #edf2f7;
            border: 1px solid #cbd5e0;
            border-radius: 20px;
            padding: 6px 12px;
            font-size: 13px;
            cursor: pointer;
            white-space: nowrap;
            transition: all 0.2s ease;
        }

        .hodos-suggestion:hover {
            background: #667eea;
            color: white;
            border-color: #667eea;
        }

        .hodos-chatbot-input {
            padding: 20px;
            border-top: 1px solid #e2e8f0;
            background: white;
        }

        .hodos-input-group {
            display: flex;
            gap: 10px;
        }

        .hodos-input-group input {
            flex: 1;
            padding: 12px 16px;
            border: 1px solid #e2e8f0;
            border-radius: 24px;
            font-size: 14px;
            outline: none;
            transition: border-color 0.2s ease;
        }

        .hodos-input-group input:focus {
            border-color: #667eea;
        }

        .hodos-input-group button {
            background: #667eea;
            color: white;
            border: none;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: background 0.2s ease;
        }

        .hodos-input-group button:hover {
            background: #5a67d8;
        }

        .hodos-input-group button:disabled {
            background: #cbd5e0;
            cursor: not-allowed;
        }

        @media (max-width: 480px) {
            .hodos-chatbot-container {
                width: 100vw;
                height: 100vh;
                bottom: 0;
                right: 0;
                border-radius: 0;
            }
        }
    `;

    // Widget HTML template
    const WIDGET_HTML = `
        <div class="hodos-chatbot-widget">
            <button class="hodos-chatbot-button" id="hodos-chat-toggle">
                <svg viewBox="0 0 24 24">
                    <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/>
                </svg>
            </button>
            <div class="hodos-chatbot-container" id="hodos-chat-container">
                <div class="hodos-chatbot-header">
                    <h3>HODOS Support</h3>
                    <button id="hodos-chat-close">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/>
                        </svg>
                    </button>
                </div>
                <div class="hodos-chatbot-messages" id="hodos-messages">
                    <div class="hodos-message bot">
                        <div class="hodos-message-bubble">
                            👋 Hi! I'm your AI assistant. How can I help you today?
                        </div>
                    </div>
                    <div class="hodos-typing-indicator" id="hodos-typing">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>
                </div>
                <div class="hodos-suggestions" id="hodos-suggestions">
                    <div class="hodos-suggestion">How do I create a campaign?</div>
                    <div class="hodos-suggestion">View pricing plans</div>
                    <div class="hodos-suggestion">Technical support</div>
                </div>
                <div class="hodos-chatbot-input">
                    <form class="hodos-input-group" id="hodos-chat-form">
                        <input type="text" placeholder="Type your message..." id="hodos-input" />
                        <button type="submit">
                            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                                <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/>
                            </svg>
                        </button>
                    </form>
                </div>
            </div>
        </div>
    `;

    class HodosChatbot {
        constructor(config = {}) {
            this.config = { ...WIDGET_CONFIG, ...config };
            this.sessionId = this.getOrCreateSessionId();
            this.isOpen = false;
            this.ws = null;
            this.reconnectAttempts = 0;
            this.maxReconnectAttempts = 5;
            
            this.init();
        }

        init() {
            // Inject styles
            const style = document.createElement('style');
            style.textContent = WIDGET_STYLES;
            document.head.appendChild(style);

            // Inject HTML
            const container = document.createElement('div');
            container.innerHTML = WIDGET_HTML;
            document.body.appendChild(container.firstElementChild);

            // Bind elements
            this.elements = {
                toggle: document.getElementById('hodos-chat-toggle'),
                container: document.getElementById('hodos-chat-container'),
                close: document.getElementById('hodos-chat-close'),
                messages: document.getElementById('hodos-messages'),
                input: document.getElementById('hodos-input'),
                form: document.getElementById('hodos-chat-form'),
                typing: document.getElementById('hodos-typing'),
                suggestions: document.getElementById('hodos-suggestions')
            };

            // Bind events
            this.bindEvents();

            // Load conversation history
            this.loadHistory();

            // Auto-open if configured
            if (this.config.autoOpen) {
                this.open();
            }
        }

        bindEvents() {
            this.elements.toggle.addEventListener('click', () => this.toggle());
            this.elements.close.addEventListener('click', () => this.close());
            this.elements.form.addEventListener('submit', (e) => {
                e.preventDefault();
                this.sendMessage();
            });

            // Suggestion clicks
            this.elements.suggestions.addEventListener('click', (e) => {
                if (e.target.classList.contains('hodos-suggestion')) {
                    this.elements.input.value = e.target.textContent;
                    this.sendMessage();
                }
            });

            // Enter key handling
            this.elements.input.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.sendMessage();
                }
            });
        }

        toggle() {
            this.isOpen ? this.close() : this.open();
        }

        open() {
            this.isOpen = true;
            this.elements.container.classList.add('open');
            this.elements.input.focus();
            
            // Connect WebSocket
            if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
                this.connectWebSocket();
            }

            // Mark as opened
            if (this.config.persistSession) {
                sessionStorage.setItem('hodos_chat_opened', 'true');
            }
        }

        close() {
            this.isOpen = false;
            this.elements.container.classList.remove('open');
            
            // Keep WebSocket open for notifications
        }

        connectWebSocket() {
            const wsUrl = `${this.config.wsUrl}/chatbot/ws/${this.sessionId}`;
            
            try {
                this.ws = new WebSocket(wsUrl);
                
                this.ws.onopen = () => {
                    console.log('Chatbot WebSocket connected');
                    this.reconnectAttempts = 0;
                };

                this.ws.onmessage = (event) => {
                    const data = JSON.parse(event.data);
                    this.handleWebSocketMessage(data);
                };

                this.ws.onerror = (error) => {
                    console.error('WebSocket error:', error);
                };

                this.ws.onclose = () => {
                    console.log('WebSocket closed');
                    this.attemptReconnect();
                };
            } catch (error) {
                console.error('Failed to connect WebSocket:', error);
                // Fall back to REST API
            }
        }

        attemptReconnect() {
            if (this.reconnectAttempts < this.maxReconnectAttempts) {
                this.reconnectAttempts++;
                const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000);
                
                setTimeout(() => {
                    console.log(`Attempting to reconnect... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
                    this.connectWebSocket();
                }, delay);
            }
        }

        handleWebSocketMessage(data) {
            switch (data.type) {
                case 'message':
                    this.displayMessage(data.data.message, 'bot');
                    this.updateSuggestions(data.data.suggestions || []);
                    break;
                case 'typing':
                    this.showTypingIndicator(data.data.is_typing);
                    break;
                case 'error':
                    console.error('Chat error:', data.error);
                    this.displayMessage('Sorry, something went wrong. Please try again.', 'bot');
                    break;
            }
        }

        async sendMessage() {
            const message = this.elements.input.value.trim();
            if (!message) return;

            // Display user message
            this.displayMessage(message, 'user');
            this.elements.input.value = '';

            // Show typing indicator
            this.showTypingIndicator(true);

            // Send via WebSocket if connected
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.ws.send(JSON.stringify({
                    message: message,
                    language: this.config.language,
                    user_id: this.getUserId(),
                    context: this.getContext()
                }));
            } else {
                // Fall back to REST API
                await this.sendViaAPI(message);
            }
        }

        async sendViaAPI(message) {
            try {
                const response = await fetch(`${this.config.apiUrl}/chatbot/message`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': this.getAuthToken() || ''
                    },
                    body: JSON.stringify({
                        message: message,
                        session_id: this.sessionId,
                        language: this.config.language,
                        context: this.getContext()
                    })
                });

                const data = await response.json();
                
                if (data.status === 'success') {
                    this.showTypingIndicator(false);
                    this.displayMessage(data.data.message, 'bot');
                    this.updateSuggestions(data.data.suggestions || []);
                } else {
                    throw new Error(data.message || 'Failed to send message');
                }
            } catch (error) {
                console.error('API error:', error);
                this.showTypingIndicator(false);
                this.displayMessage('Sorry, I couldn\'t process your message. Please try again.', 'bot');
            }
        }

        displayMessage(content, sender) {
            const messageDiv = document.createElement('div');
            messageDiv.className = `hodos-message ${sender}`;
            
            const bubble = document.createElement('div');
            bubble.className = 'hodos-message-bubble';
            bubble.textContent = content;
            
            const time = document.createElement('div');
            time.className = 'hodos-message-time';
            time.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            
            messageDiv.appendChild(bubble);
            messageDiv.appendChild(time);
            
            // Insert before typing indicator
            this.elements.messages.insertBefore(messageDiv, this.elements.typing);
            
            // Scroll to bottom
            this.elements.messages.scrollTop = this.elements.messages.scrollHeight;
            
            // Play sound if enabled
            if (this.config.enableSound && sender === 'bot') {
                this.playNotificationSound();
            }

            // Save to history
            this.saveToHistory({ content, sender, timestamp: new Date().toISOString() });
        }

        showTypingIndicator(show) {
            if (show) {
                this.elements.typing.classList.add('show');
                this.elements.messages.scrollTop = this.elements.messages.scrollHeight;
            } else {
                this.elements.typing.classList.remove('show');
            }
        }

        updateSuggestions(suggestions) {
            this.elements.suggestions.innerHTML = '';
            
            suggestions.forEach(suggestion => {
                const div = document.createElement('div');
                div.className = 'hodos-suggestion';
                div.textContent = suggestion;
                this.elements.suggestions.appendChild(div);
            });
        }

        getOrCreateSessionId() {
            if (this.config.persistSession) {
                let sessionId = sessionStorage.getItem('hodos_chat_session');
                if (!sessionId) {
                    sessionId = this.generateSessionId();
                    sessionStorage.setItem('hodos_chat_session', sessionId);
                }
                return sessionId;
            }
            return this.generateSessionId();
        }

        generateSessionId() {
            return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
                const r = Math.random() * 16 | 0;
                const v = c === 'x' ? r : (r & 0x3 | 0x8);
                return v.toString(16);
            });
        }

        getUserId() {
            // Get from your auth system
            return window.HODOS_USER_ID || null;
        }

        getAuthToken() {
            // Get from your auth system
            return window.HODOS_AUTH_TOKEN || null;
        }

        getContext() {
            return {
                page: window.location.pathname,
                referrer: document.referrer,
                userAgent: navigator.userAgent
            };
        }

        saveToHistory(message) {
            if (!this.config.persistSession) return;
            
            const history = JSON.parse(sessionStorage.getItem('hodos_chat_history') || '[]');
            history.push(message);
            
            // Keep last 50 messages
            if (history.length > 50) {
                history.shift();
            }
            
            sessionStorage.setItem('hodos_chat_history', JSON.stringify(history));
        }

        loadHistory() {
            if (!this.config.persistSession) return;
            
            const history = JSON.parse(sessionStorage.getItem('hodos_chat_history') || '[]');
            
            // Clear default message if we have history
            if (history.length > 0) {
                this.elements.messages.innerHTML = '';
                this.elements.messages.appendChild(this.elements.typing);
                
                history.forEach(msg => {
                    this.displayMessage(msg.content, msg.sender);
                });
            }
        }

        playNotificationSound() {
            // Simple beep sound
            const audio = new Audio('data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBCuBzvLZiTYIHWq+8OScTgwOUarm7blmFgU7k9n1unEiBC13yO/eizEIHWq+8OWT');
            audio.volume = 0.1;
            audio.play().catch(() => {});
        }
    }

    // Initialize widget
    window.HodosChatbot = HodosChatbot;
    
    // Auto-initialize if configured
    if (window.HODOS_CHATBOT_AUTO_INIT !== false) {
        document.addEventListener('DOMContentLoaded', () => {
            window.hodosChatbot = new HodosChatbot(window.HODOS_CHATBOT_CONFIG || {});
        });
    }
})();