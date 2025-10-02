let currentSessionId = 'default';
let eventSource = null;

// DOM elements
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const newChatBtn = document.getElementById('newChatBtn');
const sessionIdSpan = document.getElementById('sessionId');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    messageInput.addEventListener('input', handleInputChange);
    messageInput.addEventListener('keydown', handleKeyDown);
    sendBtn.addEventListener('click', sendMessage);
    newChatBtn.addEventListener('click', createNewSession);
});

function handleInputChange() {
    // Auto-resize textarea
    messageInput.style.height = 'auto';
    messageInput.style.height = messageInput.scrollHeight + 'px';

    // Enable/disable send button
    sendBtn.disabled = messageInput.value.trim() === '';
}

function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        if (!sendBtn.disabled) {
            sendMessage();
        }
    }
}

async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message) return;

    // Disable input
    messageInput.disabled = true;
    sendBtn.disabled = true;

    // Add user message to chat
    addMessage('user', message);

    // Clear input
    messageInput.value = '';
    messageInput.style.height = 'auto';

    // Add typing indicator
    const typingId = addTypingIndicator();

    try {
        // Create assistant message
        const assistantMessageId = addMessage('assistant', '');

        // Connect to SSE endpoint
        eventSource = new EventSource(`/chat?message=${encodeURIComponent(message)}&session_id=${currentSessionId}`);

        let fullResponse = '';

        eventSource.addEventListener('start', (e) => {
            const data = JSON.parse(e.data);
            console.log('Started:', data.message);
        });

        eventSource.addEventListener('message', (e) => {
            const data = JSON.parse(e.data);
            fullResponse += data.content;
            updateMessage(assistantMessageId, fullResponse);
        });

        eventSource.addEventListener('complete', (e) => {
            console.log('Completed');
            eventSource.close();
            removeTypingIndicator(typingId);
            enableInput();
        });

        eventSource.addEventListener('error', (e) => {
            console.error('SSE Error:', e);
            if (e.data) {
                const data = JSON.parse(e.data);
                updateMessage(assistantMessageId, `❌ Error: ${data.error}`);
            }
            eventSource.close();
            removeTypingIndicator(typingId);
            enableInput();
        });

        eventSource.onerror = (e) => {
            console.error('Connection error:', e);
            eventSource.close();
            removeTypingIndicator(typingId);
            enableInput();
        };

    } catch (error) {
        console.error('Error:', error);
        removeTypingIndicator(typingId);
        addMessage('assistant', `❌ Error: ${error.message}`, true);
        enableInput();
    }
}

function addMessage(role, content, isError = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}${isError ? ' error' : ''}`;
    messageDiv.id = `msg-${Date.now()}-${Math.random()}`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = role === 'user' ? '👤' : '🤖';

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = content;

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);

    // Remove welcome message if it exists
    const welcomeMessage = chatMessages.querySelector('.welcome-message');
    if (welcomeMessage) {
        welcomeMessage.remove();
    }

    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    return messageDiv.id;
}

function updateMessage(messageId, content) {
    const messageDiv = document.getElementById(messageId);
    if (messageDiv) {
        const contentDiv = messageDiv.querySelector('.message-content');
        contentDiv.textContent = content;
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}

function addTypingIndicator() {
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message assistant';
    typingDiv.id = `typing-${Date.now()}`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = '🤖';

    const typingIndicator = document.createElement('div');
    typingIndicator.className = 'message-content';
    typingIndicator.innerHTML = '<div class="typing-indicator"><span></span><span></span><span></span></div>';

    typingDiv.appendChild(avatar);
    typingDiv.appendChild(typingIndicator);

    chatMessages.appendChild(typingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    return typingDiv.id;
}

function removeTypingIndicator(typingId) {
    const typingDiv = document.getElementById(typingId);
    if (typingDiv) {
        typingDiv.remove();
    }
}

function enableInput() {
    messageInput.disabled = false;
    messageInput.focus();
    handleInputChange();
}

async function createNewSession() {
    try {
        const response = await fetch('/new-session', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();
        currentSessionId = data.session_id;
        sessionIdSpan.textContent = currentSessionId;

        // Clear chat
        chatMessages.innerHTML = `
            <div class="welcome-message">
                <h2>New Chat Session Started!</h2>
                <p>Session ID: <strong>${currentSessionId}</strong></p>
                <p>I'm ready to help you with any questions. I can:</p>
                <ul>
                    <li>🔍 Search the web for current information</li>
                    <li>📚 Look up facts on Wikipedia</li>
                    <li>🔢 Perform mathematical calculations</li>
                    <li>🧠 Remember our conversation</li>
                </ul>
                <p>What would you like to know?</p>
            </div>
        `;

        messageInput.focus();
    } catch (error) {
        console.error('Error creating new session:', error);
        alert('Failed to create new session');
    }
}

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (eventSource) {
        eventSource.close();
    }
});
