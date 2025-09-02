// YouTube Comment Fetcher JavaScript
document.addEventListener('DOMContentLoaded', function() {
    const searchInput = document.getElementById('searchInput');
    const searchBtn = document.getElementById('searchBtn');
    const loading = document.getElementById('loading');
    const results = document.getElementById('results');
    const errorDiv = document.getElementById('error');
    const errorText = document.getElementById('errorText');

    // Search functionality
    async function performSearch() {
        const query = searchInput.value.trim();
        if (!query) {
            showError('Please enter a search query!');
            return;
        }

        // Show loading state
        showLoading();
        hideResults();
        hideError();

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
                throw new Error(data.error || 'Search failed');
            }

            displayResults(data);
        } catch (error) {
            showError(error.message);
        } finally {
            hideLoading();
        }
    }

    // Event listeners
    searchBtn.addEventListener('click', performSearch);
    searchInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            performSearch();
        }
    });

    // UI state functions
    function showLoading() {
        loading.style.display = 'block';
    }

    function hideLoading() {
        loading.style.display = 'none';
    }

    function showResults() {
        results.style.display = 'block';
    }

    function hideResults() {
        results.style.display = 'none';
    }

    function showError(message) {
        errorText.textContent = message;
        errorDiv.style.display = 'block';
    }

    function hideError() {
        errorDiv.style.display = 'none';
    }

    // Display search results
    function displayResults(data) {
        // Update video information
        document.getElementById('videoThumbnail').src = data.video_info.thumbnail;
        document.getElementById('videoTitle').textContent = data.video_info.title;
        document.getElementById('videoChannel').textContent = `by ${data.video_info.channel}`;
        document.getElementById('videoPublished').textContent = formatDate(data.video_info.published_at);
        document.getElementById('videoDescription').textContent = data.video_info.description;

        // Update comment count
        document.getElementById('commentCount').textContent = `(${data.total_comments})`;

        // Display comments
        const commentsList = document.getElementById('commentsList');
        commentsList.innerHTML = '';

        if (data.comments.length === 0) {
            commentsList.innerHTML = '<p class="no-comments">No comments found for this video.</p>';
        } else {
            data.comments.forEach((comment, index) => {
                const commentCard = createCommentCard(comment, index);
                commentsList.appendChild(commentCard);
            });
        }

        showResults();
    }

    // Create comment card element
    function createCommentCard(comment, index) {
        const card = document.createElement('div');
        card.className = 'comment-card';
        card.style.animationDelay = `${index * 0.1}s`;

        card.innerHTML = `
            <div class="comment-header">
                <div class="comment-author">
                    ${comment.author_profile ?
                        `<img src="${comment.author_profile}" alt="${comment.author}" class="comment-avatar">` :
                        '<div class="comment-avatar" style="background: var(--gradient); display: flex; align-items: center; justify-content: center; color: white; font-weight: bold;">' + comment.author.charAt(0).toUpperCase() + '</div>'
                    }
                    <span>${comment.author}</span>
                </div>
                <div class="comment-meta">
                    <span>${formatDate(comment.published_at)}</span>
                    <div class="comment-likes">
                        <i class="fas fa-heart"></i>
                        <span>${comment.likes}</span>
                    </div>
                </div>
            </div>
            <div class="comment-text">${comment.text}</div>
        `;

        return card;
    }

    // Format date for display
    function formatDate(dateString) {
        const date = new Date(dateString);
        const now = new Date();
        const diffTime = Math.abs(now - date);
        const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

        if (diffDays === 1) {
            return '1 day ago';
        } else if (diffDays < 7) {
            return `${diffDays} days ago`;
        } else if (diffDays < 30) {
            const weeks = Math.floor(diffDays / 7);
            return `${weeks} week${weeks > 1 ? 's' : ''} ago`;
        } else if (diffDays < 365) {
            const months = Math.floor(diffDays / 30);
            return `${months} month${months > 1 ? 's' : ''} ago`;
        } else {
            const years = Math.floor(diffDays / 365);
            return `${years} year${years > 1 ? 's' : ''} ago`;
        }
    }

    // Add some interactive features
    searchInput.addEventListener('input', function() {
        if (this.value.trim()) {
            searchBtn.style.transform = 'scale(1.05)';
        } else {
            searchBtn.style.transform = 'scale(1)';
        }
    });

    // Add smooth scrolling for results
    function scrollToResults() {
        results.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // Modify performSearch to scroll to results
    const originalPerformSearch = performSearch;
    performSearch = async function() {
        await originalPerformSearch();
        setTimeout(scrollToResults, 500);
    };
});
