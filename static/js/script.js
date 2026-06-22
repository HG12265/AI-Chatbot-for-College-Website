// Frontend Script for AI Chatbot for College Website

document.addEventListener('DOMContentLoaded', function() {
    // ==================== SIDEBAR & RESPONSIVENESS ====================
    const mobileToggle = document.getElementById('mobile-toggle');
    const sidebar = document.querySelector('.sidebar');
    
    if (mobileToggle && sidebar) {
        mobileToggle.addEventListener('click', function(e) {
            sidebar.classList.toggle('open');
            e.stopPropagation();
        });

        // Close sidebar if user clicks outside of it on mobile
        document.addEventListener('click', function(e) {
            if (sidebar.classList.contains('open') && !sidebar.contains(e.target) && e.target !== mobileToggle) {
                sidebar.classList.remove('open');
            }
        });
    }

    // ==================== TOAST AUTO-CLOSE ====================
    const toasts = document.querySelectorAll('.toast');
    toasts.forEach(toast => {
        // Auto-fade after 5 seconds
        setTimeout(() => {
            toast.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(-20px)';
            setTimeout(() => toast.remove(), 500);
        }, 5000);

        // Manual close
        const closeBtn = toast.querySelector('.toast-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => {
                toast.remove();
            });
        }
    });

    // ==================== CHATBOT WIDGET CONTROLS ====================
    const chatbotFab = document.getElementById('chatbot-fab');
    const chatWindow = document.getElementById('chat-window');
    const chatCloseBtn = document.getElementById('chat-close-btn');
    const chatInput = document.getElementById('chat-input');
    const chatSendBtn = document.getElementById('chat-send-btn');
    const chatMessages = document.getElementById('chat-messages');

    if (chatbotFab && chatWindow) {
        // Open/Close toggle
        chatbotFab.addEventListener('click', function() {
            chatWindow.classList.toggle('open');
            if (chatWindow.classList.contains('open')) {
                chatInput.focus();
                scrollToBottom();
            }
        });

        if (chatCloseBtn) {
            chatCloseBtn.addEventListener('click', function() {
                chatWindow.classList.remove('open');
            });
        }

        // Send message event
        if (chatSendBtn && chatInput) {
            chatSendBtn.addEventListener('click', function() {
                submitChatMessage();
            });

            chatInput.addEventListener('keydown', function(e) {
                if (e.key === 'Enter') {
                    submitChatMessage();
                }
            });
        }

        // Add Quick Chip event handlers
        setupChips();
    }

    // Submit User Message to Flask API
    function submitChatMessage() {
        const queryText = chatInput.value.trim();
        if (!queryText) return;

        // Append User Bubble
        appendMessageBubble(queryText, 'user');
        chatInput.value = '';
        scrollToBottom();

        // Show Typing Indicator
        showTypingIndicator();

        // POST query to Flask Backend
        fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message: queryText })
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('API communication error');
            }
            return response.json();
        })
        .then(data => {
            removeTypingIndicator();
            if (data.bot_response) {
                // Append Bot Bubble
                appendMessageBubble(data.bot_response, 'bot');
            } else {
                appendMessageBubble("Sorry, I encountered an issue parsing the response.", 'bot');
            }
            scrollToBottom();
        })
        .catch(err => {
            console.error("Chat Error:", err);
            removeTypingIndicator();
            appendMessageBubble("Network connection error. Please try again later.", 'bot');
            scrollToBottom();
        });
    }

    function appendMessageBubble(text, sender) {
        if (!chatMessages) return;

        const bubble = document.createElement('div');
        bubble.className = `message-bubble msg-${sender}`;
        bubble.textContent = text;
        chatMessages.appendChild(bubble);
    }

    function showTypingIndicator() {
        if (!chatMessages) return;

        // Check if typing indicator already exists
        if (document.getElementById('typing-indicator')) return;

        const indicator = document.createElement('div');
        indicator.id = 'typing-indicator';
        indicator.className = 'typing-bubble';
        
        for (let i = 0; i < 3; i++) {
            const dot = document.createElement('div');
            dot.className = 'typing-dot';
            indicator.appendChild(dot);
        }
        
        chatMessages.appendChild(indicator);
        scrollToBottom();
    }

    function removeTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) {
            indicator.remove();
        }
    }

    function scrollToBottom() {
        if (chatMessages) {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }
    }

    function setupChips() {
        // Query chips inside chat widget
        const chips = document.querySelectorAll('.query-chip');
        chips.forEach(chip => {
            chip.addEventListener('click', function() {
                const query = this.getAttribute('data-query') || this.textContent;
                chatInput.value = query;
                submitChatMessage();
            });
        });

        // Hero/landing section chips that open the chat and fill query
        const landingChips = document.querySelectorAll('.landing-chip');
        landingChips.forEach(chip => {
            chip.addEventListener('click', function() {
                const query = this.getAttribute('data-query') || this.textContent;
                
                // Open chatbot widget
                if (chatWindow && !chatWindow.classList.contains('open')) {
                    chatWindow.classList.add('open');
                }
                
                if (chatInput) {
                    chatInput.value = query;
                    submitChatMessage();
                }
            });
        });
    }

    // ==================== DYNAMIC SEARCH & FILTERS ====================
    
    // 1. FAQ Management Filtering (faqs.html)
    const faqSearch = document.getElementById('faq-search-input');
    const faqCategorySelect = document.getElementById('faq-category-filter');
    const faqStatusSelect = document.getElementById('faq-status-filter');
    const faqTableRows = document.querySelectorAll('.faq-table-row');

    if (faqTableRows.length > 0) {
        const runFaqFilters = () => {
            const query = faqSearch ? faqSearch.value.toLowerCase().trim() : '';
            const category = faqCategorySelect ? faqCategorySelect.value : '';
            const status = faqStatusSelect ? faqStatusSelect.value : '';

            let visibleCount = 0;
            
            faqTableRows.forEach(row => {
                const questionText = row.querySelector('.faq-q-cell').textContent.toLowerCase();
                const answerText = row.querySelector('.faq-a-cell').textContent.toLowerCase();
                const keywordsText = row.querySelector('.faq-k-cell') ? row.querySelector('.faq-k-cell').textContent.toLowerCase() : '';
                const rowCategory = row.getAttribute('data-category');
                const rowStatus = row.getAttribute('data-status');

                const matchesQuery = !query || questionText.includes(query) || answerText.includes(query) || keywordsText.includes(query);
                const matchesCategory = !category || rowCategory === category;
                const matchesStatus = !status || rowStatus === status;

                if (matchesQuery && matchesCategory && matchesStatus) {
                    row.style.display = '';
                    visibleCount++;
                } else {
                    row.style.display = 'none';
                }
            });

            // Handle empty state row if everything is filtered out
            const emptyRow = document.getElementById('faq-empty-row');
            if (emptyRow) {
                emptyRow.style.display = visibleCount === 0 ? '' : 'none';
            }
        };

        if (faqSearch) faqSearch.addEventListener('input', runFaqFilters);
        if (faqCategorySelect) faqCategorySelect.addEventListener('change', runFaqFilters);
        if (faqStatusSelect) faqStatusSelect.addEventListener('change', runFaqFilters);
    }

    // 2. Chat History Filtering (chat_history.html)
    const chatSearch = document.getElementById('chat-search-input');
    const chatCategorySelect = document.getElementById('chat-category-filter');
    const chatConfidenceSelect = document.getElementById('chat-confidence-filter');
    const chatTableRows = document.querySelectorAll('.chat-table-row');

    if (chatTableRows.length > 0) {
        const runChatFilters = () => {
            const query = chatSearch ? chatSearch.value.toLowerCase().trim() : '';
            const category = chatCategorySelect ? chatCategorySelect.value : '';
            const confidenceRange = chatConfidenceSelect ? chatConfidenceSelect.value : '';

            let visibleCount = 0;

            chatTableRows.forEach(row => {
                const questionText = row.querySelector('.chat-q-cell').textContent.toLowerCase();
                const responseText = row.querySelector('.chat-r-cell').textContent.toLowerCase();
                const rowCategory = row.getAttribute('data-category');
                const rowConfidence = parseFloat(row.getAttribute('data-confidence'));
                const rowFallback = parseInt(row.getAttribute('data-fallback'));

                const matchesQuery = !query || questionText.includes(query) || responseText.includes(query);
                const matchesCategory = !category || rowCategory === category;
                
                let matchesConfidence = true;
                if (confidenceRange === 'high') {
                    matchesConfidence = rowConfidence >= 70.0 && rowFallback === 0;
                } else if (confidenceRange === 'mid') {
                    matchesConfidence = rowConfidence >= 45.0 && rowConfidence < 70.0 && rowFallback === 0;
                } else if (confidenceRange === 'low') {
                    matchesConfidence = rowConfidence < 45.0 || rowFallback === 1;
                } else if (confidenceRange === 'fallback') {
                    matchesConfidence = rowFallback === 1;
                }

                if (matchesQuery && matchesCategory && matchesConfidence) {
                    row.style.display = '';
                    visibleCount++;
                } else {
                    row.style.display = 'none';
                }
            });

            // Handle empty state row
            const emptyRow = document.getElementById('chat-empty-row');
            if (emptyRow) {
                emptyRow.style.display = visibleCount === 0 ? '' : 'none';
            }
        };

        if (chatSearch) chatSearch.addEventListener('input', runChatFilters);
        if (chatCategorySelect) chatCategorySelect.addEventListener('change', runChatFilters);
        if (chatConfidenceSelect) chatConfidenceSelect.addEventListener('change', runChatFilters);
    }

    // ==================== DELETE MODAL CONFIRMATION ====================
    window.confirmDelete = function(event, message, url) {
        event.preventDefault();
        
        // Check if modal container exists
        let overlay = document.getElementById('delete-modal-overlay');
        if (!overlay) {
            // Create modal elements dynamically
            overlay = document.createElement('div');
            overlay.id = 'delete-modal-overlay';
            overlay.className = 'delete-modal-overlay';
            
            overlay.innerHTML = `
                <div class="delete-modal">
                    <div class="delete-modal-header">
                        <span class="delete-modal-icon">⚠️</span>
                        <h3>Confirm Action</h3>
                    </div>
                    <p id="delete-modal-message">${message}</p>
                    <div class="delete-modal-actions">
                        <button id="delete-modal-cancel" class="btn btn-secondary">Cancel</button>
                        <a id="delete-modal-confirm" href="#" class="btn btn-primary btn-danger">Confirm Delete</a>
                    </div>
                </div>
            `;
            document.body.appendChild(overlay);
        } else {
            document.getElementById('delete-modal-message').textContent = message;
        }

        const confirmBtn = document.getElementById('delete-modal-confirm');
        confirmBtn.setAttribute('href', url);

        const cancelBtn = document.getElementById('delete-modal-cancel');
        
        const closeModal = () => {
            overlay.classList.remove('active');
        };

        cancelBtn.onclick = closeModal;
        overlay.onclick = function(e) {
            if (e.target === overlay) closeModal();
        };

        // Open modal
        setTimeout(() => {
            overlay.classList.add('active');
        }, 10);
    };
});
