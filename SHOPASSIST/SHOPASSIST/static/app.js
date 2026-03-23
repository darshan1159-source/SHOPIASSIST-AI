const chatContainer = document.getElementById('chatContainer');
const userInput = document.getElementById('userInput');
const sendButton = document.getElementById('sendButton');

// Track if welcome message is shown
let welcomeShown = true;
let conversationId = 'user_' + Date.now();

// Typing effect for bot messages
function typeWriter(element, text, speed = 30) {
    return new Promise((resolve) => {
        let i = 0;
        element.textContent = '';
        
        function type() {
            if (i < text.length) {
                element.textContent += text.charAt(i);
                i++;
                setTimeout(type, speed);
            } else {
                resolve();
            }
        }
        
        type();
    });
}

// Add message with typing animation
async function addMessage(text, isUser = false, products = null) {
    // Remove welcome message on first interaction
    if (welcomeShown && isUser) {
        const welcome = document.querySelector('.welcome-message');
        if (welcome) {
            welcome.style.animation = 'fadeOut 0.3s ease-out';
            setTimeout(() => welcome.remove(), 300);
            welcomeShown = false;
        }
    }
    
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message';
    
    if (isUser) {
        messageDiv.innerHTML = `
            <div class="user-message">
                <div class="message-content">${escapeHtml(text)}</div>
            </div>
        `;
    } else {
        messageDiv.innerHTML = `
            <div class="bot-message">
                <div class="message-content"></div>
            </div>
        `;
    }
    
    chatContainer.appendChild(messageDiv);
    scrollToBottom();
    
    // Typing animation for bot messages
    if (!isUser) {
        const contentElement = messageDiv.querySelector('.message-content');
        await typeWriter(contentElement, text, 20);
        
        // Add product after typing finishes (SINGLE PRODUCT ONLY)
        if (products && products.length > 0) {
            await new Promise(resolve => setTimeout(resolve, 400));
            addSingleProduct(messageDiv, products[0]);
        }
    }
}

// Add single product card with animation
function addSingleProduct(messageDiv, product) {
    const productContainer = document.createElement('div');
    productContainer.style.marginTop = '16px';
    
    const card = document.createElement('div');
    card.className = 'product-card';
    card.style.maxWidth = '500px';
    card.style.animation = 'scaleIn 0.5s ease-out';
    
    card.innerHTML = `
        <div class="product-header">
            <div class="product-name">${escapeHtml(product.name)}</div>
            <div class="product-brand">
                ${escapeHtml(product.brand)}
                <span class="rating">
                    ⭐ ${product.rating}/5
                </span>
            </div>
        </div>
        <div class="product-price">₹${product.price.toLocaleString('en-IN')}</div>
        <div class="product-description">${escapeHtml(product.description)}</div>
        <div class="product-actions">
            <button class="action-btn primary" onclick="handlePurchase('${escapeHtml(product.name)}')">
                I'll take this! 🛒
            </button>
            <button class="action-btn secondary" onclick="handleMoreOptions()">
                Show more options
            </button>
        </div>
    `;
    
    productContainer.appendChild(card);
    messageDiv.querySelector('.bot-message').appendChild(productContainer);
    scrollToBottom();
}

// Handle purchase action
function handlePurchase(productName) {
    addMessage(`Great! I want to buy the ${productName}`, true);
    setTimeout(() => {
        addMessage('Perfect choice! In a real app, this would take you to checkout. For now, would you like to search for something else?', false);
    }, 1000);
}

// Handle more options request
async function handleMoreOptions() {
    await addMessage('Show me more options', true);
    await sendMessageToAPI('Show me more options in this category');
}

// Show typing indicator
function showTypingIndicator() {
    const typingDiv = document.createElement('div');
    typingDiv.className = 'typing-indicator';
    typingDiv.id = 'typingIndicator';
    typingDiv.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;
    chatContainer.appendChild(typingDiv);
    scrollToBottom();
}

// Remove typing indicator
function removeTypingIndicator() {
    const typing = document.getElementById('typingIndicator');
    if (typing) typing.remove();
}

// Send message to API
async function sendMessageToAPI(message) {
    showTypingIndicator();
    
    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                message: message,
                conversation_id: conversationId
            })
        });
        
        const data = await response.json();
        
        // Simulate natural delay
        await new Promise(resolve => setTimeout(resolve, 800));
        
        removeTypingIndicator();
        
        // Add bot response with typing animation
        await addMessage(data.message, false, data.products);
        
    } catch (error) {
        removeTypingIndicator();
        await addMessage('Sorry, something went wrong. Please try again!', false);
        console.error('Error:', error);
    }
}

// Send message
async function sendMessage() {
    const message = userInput.value.trim();
    if (!message) return;
    
    // Disable input
    userInput.disabled = true;
    sendButton.disabled = true;
    
    // Add user message
    await addMessage(message, true);
    userInput.value = '';
    
    // Send to API
    await sendMessageToAPI(message);
    
    // Re-enable input
    userInput.disabled = false;
    sendButton.disabled = false;
    userInput.focus();
}

// Quick message
async function sendQuickMessage(message) {
    userInput.value = message;
    await sendMessage();
}

// Scroll to bottom smoothly
function scrollToBottom() {
    setTimeout(() => {
        chatContainer.scrollTo({
            top: chatContainer.scrollHeight,
            behavior: 'smooth'
        });
    }, 100);
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Focus input on load
window.addEventListener('load', () => {
    userInput.focus();
});

// Add fade out animation
const style = document.createElement('style');
style.textContent = `
    @keyframes fadeOut {
        from {
            opacity: 1;
            transform: translateY(0);
        }
        to {
            opacity: 0;
            transform: translateY(-20px);
        }
    }
`;
document.head.appendChild(style);
