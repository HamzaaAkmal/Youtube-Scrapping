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
        const numVideos = parseInt(document.getElementById('numVideos').value);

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
                body: JSON.stringify({
                    query: query,
                    num_videos: numVideos
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Search failed');
            }

            displayBatchResults(data);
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

    // Display batch search results
    function displayBatchResults(data) {
        // Update summary stats
        document.getElementById('totalVideos').textContent = data.total_videos;
        document.getElementById('totalComments').textContent = data.total_comments;
        document.getElementById('batchId').textContent = data.batch_id || 'N/A';

        // Display videos
        const videosContainer = document.getElementById('videosContainer');
        videosContainer.innerHTML = '';

        data.videos.forEach((videoData, index) => {
            const videoCard = createVideoBatchCard(videoData, index);
            videosContainer.appendChild(videoCard);
        });

        showResults();
    }

    // Create video batch card element
    function createVideoBatchCard(videoData, index) {
        const card = document.createElement('div');
        card.className = 'video-batch-card';
        card.style.animationDelay = `${index * 0.1}s`;

        const video = videoData.video_info;
        const comments = videoData.comments;

        card.innerHTML = `
            <div class="video-header">
                <img src="${video.thumbnail}" alt="${video.title}" class="video-thumbnail-batch">
                <div class="video-header-content">
                    <h4>${video.title}</h4>
                    <p class="video-channel">by ${video.channel}</p>
                    <div class="video-stats">
                        <span><i class="fas fa-calendar"></i> ${formatDate(video.published_at)}</span>
                        <span><i class="fas fa-comments"></i> ${comments.length} comments</span>
                    </div>
                </div>
            </div>
            <div class="video-comments-section">
                <h5><i class="fas fa-comment-dots"></i> Comments</h5>
                <div class="video-comments-list">
                    ${comments.length > 0 ?
                        comments.slice(0, 10).map(comment => createCommentHTML(comment)).join('') :
                        '<p class="no-comments">No comments available for this video.</p>'
                    }
                    ${comments.length > 10 ? `<p class="more-comments">... and ${comments.length - 10} more comments</p>` : ''}
                </div>
            </div>
        `;

        return card;
    }

    // Create comment HTML for batch display
    function createCommentHTML(comment) {
        return `
            <div class="comment-card">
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
                <div class="comment-text">${comment.text.length > 150 ? comment.text.substring(0, 150) + '...' : comment.text}</div>
            </div>
        `;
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
