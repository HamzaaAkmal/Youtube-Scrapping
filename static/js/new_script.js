// YouTube Sentiment Analyzer JavaScript
document.addEventListener('DOMContentLoaded', function() {
    const messageInput = document.getElementById('messageInput');
    const sendBtn = document.getElementById('sendBtn');
    const chatMessages = document.getElementById('chatMessages');
    const processingIndicator = document.getElementById('processingIndicator');
    const newChatBtn = document.getElementById('newChatBtn');
    const charCount = document.getElementById('charCount');

    let currentStep = 0;
    const steps = ['step1', 'step2', 'step3'];

    // Auto-resize textarea
    messageInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 200) + 'px';
        updateCharCount();
        updateSendButton();
    });

    // Character count
    function updateCharCount() {
        charCount.textContent = messageInput.value.length;
    }

    // Send button state
    function updateSendButton() {
        const hasText = messageInput.value.trim().length > 0;
        sendBtn.disabled = !hasText;
    }

    // Enter to send
    messageInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            if (!sendBtn.disabled) {
                sendMessage();
            }
        }
    });

    // Send button click
    sendBtn.addEventListener('click', sendMessage);

    // New chat
    newChatBtn.addEventListener('click', function() {
        // Clear all messages except welcome
        const messages = chatMessages.querySelectorAll('.message-wrapper');
        for (let i = 1; i < messages.length; i++) {
            messages[i].remove();
        }
        processingIndicator.classList.add('hidden');
        messageInput.value = '';
        updateCharCount();
        updateSendButton();
        messageInput.focus();
    });

    async function sendMessage() {
        const query = messageInput.value.trim();
        if (!query) return;

        // Add user message
        addMessage(query, 'user');

        // Clear input
        messageInput.value = '';
        updateCharCount();
        updateSendButton();
        messageInput.style.height = 'auto';

        // Show processing
        showProcessing();

        try {
            const response = await fetch('/search', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ query: query })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Analysis failed');
            }

            // Hide processing
            hideProcessing();

            // Add AI response with analysis
            addAnalysisMessage(data);

        } catch (error) {
            hideProcessing();
            addErrorMessage(error.message);
        }
    }

    function addMessage(text, type = 'user') {
        const messageWrapper = document.createElement('div');
        messageWrapper.className = `message-wrapper ${type}-message`;

        const avatar = type === 'user' ? 'U' : '🤖';
        const author = type === 'user' ? 'You' : 'YouTube AI';

        messageWrapper.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content">
                <div class="message-header">
                    <span class="message-author">${author}</span>
                    <span class="message-time">Just now</span>
                </div>
                <div class="message-text">${text}</div>
            </div>
        `;

        chatMessages.appendChild(messageWrapper);
        scrollToBottom();
    }

    function addAnalysisMessage(data) {
        const messageWrapper = document.createElement('div');
        messageWrapper.className = 'message-wrapper ai-message';

        const analysis = data.analysis || {};

        messageWrapper.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content">
                <div class="message-header">
                    <span class="message-author">YouTube AI</span>
                    <span class="message-time">Just now</span>
                </div>
                <div class="message-text">
                    <div class="analysis-results">
                        <div class="analysis-card">
                            <div class="analysis-header">
                                <i class="fas fa-chart-line"></i>
                                <span class="analysis-title">Sentiment Analysis Results</span>
                            </div>
                            <div class="analysis-content">
                                <div class="analysis-item">
                                    <div class="analysis-label">Most Negative Feedback</div>
                                    <div class="analysis-value">${analysis.most_negative || 'No significant negative feedback found'}</div>
                                </div>
                                <div class="analysis-item">
                                    <div class="analysis-label">Most Positive Feedback</div>
                                    <div class="analysis-value">${analysis.most_positive || 'No significant positive feedback found'}</div>
                                </div>
                                <div class="recommendation-score">
                                    <div class="score-display">${analysis.recommendation_score || 0}</div>
                                    <div class="score-label">Recommendation Score</div>
                                </div>
                            </div>
                        </div>

                        <p><strong>Analysis Summary:</strong> ${data.total_videos} videos analyzed, ${data.total_comments} comments processed</p>
                        <p><em>${analysis.analysis || 'Analysis completed successfully'}</em></p>
                    </div>
                </div>
            </div>
        `;

        chatMessages.appendChild(messageWrapper);
        scrollToBottom();
    }

    function addErrorMessage(error) {
        const messageWrapper = document.createElement('div');
        messageWrapper.className = 'message-wrapper ai-message';

        messageWrapper.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content">
                <div class="message-header">
                    <span class="message-author">YouTube AI</span>
                    <span class="message-time">Just now</span>
                </div>
                <div class="message-text">
                    <div style="color: var(--error-color);">
                        <i class="fas fa-exclamation-triangle"></i>
                        <strong>Error:</strong> ${error}
                    </div>
                    <p>Please try again or check your API configuration.</p>
                </div>
            </div>
        `;

        chatMessages.appendChild(messageWrapper);
        scrollToBottom();
    }

    function showProcessing() {
        processingIndicator.classList.remove('hidden');
        currentStep = 0;
        updateProcessingStep();
    }

    function hideProcessing() {
        processingIndicator.classList.add('hidden');
    }

    function updateProcessingStep() {
        // Update step indicators
        steps.forEach((stepId, index) => {
            const step = document.getElementById(stepId);
            if (index === currentStep) {
                step.classList.add('active');
            } else {
                step.classList.remove('active');
            }
        });

        // Update processing text
        const texts = [
            'Finding relevant videos...',
            'Extracting comments...',
            'AI sentiment analysis...'
        ];
        document.getElementById('processingText').textContent = texts[currentStep];

        // Auto-advance steps (simulate progress)
        if (currentStep < steps.length - 1) {
            setTimeout(() => {
                currentStep++;
                updateProcessingStep();
            }, 2000);
        }
    }

    function scrollToBottom() {
        setTimeout(() => {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }, 100);
    }

    // Initialize
    updateCharCount();
    updateSendButton();
    messageInput.focus();
});
