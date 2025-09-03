// Simple test to check if button click works
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded');
    
    const searchBtn = document.getElementById('searchBtn');
    const searchInput = document.getElementById('searchInput');
    const loading = document.getElementById('loading');
    const results = document.getElementById('results');
    const errorDiv = document.getElementById('error');
    const errorText = document.getElementById('errorText');
    
    console.log('Elements found:', {
        searchBtn: !!searchBtn,
        searchInput: !!searchInput,
        loading: !!loading,
        results: !!results,
        errorDiv: !!errorDiv,
        errorText: !!errorText
    });
    
    if (searchBtn) {
        searchBtn.addEventListener('click', function() {
            console.log('Button clicked!');
            performSearch();
        });
    } else {
        console.error('Search button not found!');
    }
    
    if (searchInput) {
        searchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                console.log('Enter pressed!');
                performSearch();
            }
        });
    }
    
    async function performSearch() {
        console.log('performSearch called');
        
        const query = searchInput ? searchInput.value.trim() : '';
        const numVideosElement = document.getElementById('numVideos');
        const numVideos = numVideosElement ? parseInt(numVideosElement.value) : 10;
        
        console.log('Search params:', { query, numVideos });
        
        if (!query) {
            showError('Please enter a search query!');
            return;
        }
        
        // Show loading
        showLoading();
        hideResults();
        hideError();
        
        try {
            console.log('Sending request to /search');
            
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
            
            console.log('Response status:', response.status);
            
            const data = await response.json();
            console.log('Response data:', data);
            
            if (!response.ok) {
                throw new Error(data.error || 'Search failed');
            }
            
            displayResults(data);
            
        } catch (error) {
            console.error('Error:', error);
            showError(error.message);
        } finally {
            hideLoading();
        }
    }
    
    function showLoading() {
        if (loading) loading.style.display = 'block';
    }
    
    function hideLoading() {
        if (loading) loading.style.display = 'none';
    }
    
    function showResults() {
        if (results) results.style.display = 'block';
    }
    
    function hideResults() {
        if (results) results.style.display = 'none';
    }
    
    function showError(message) {
        if (errorText) errorText.textContent = message;
        if (errorDiv) errorDiv.style.display = 'block';
    }
    
    function hideError() {
        if (errorDiv) errorDiv.style.display = 'none';
    }
    
    function displayResults(data) {
        console.log('Displaying results:', data);
        
        // Update summary stats
        const totalVideos = document.getElementById('totalVideos');
        const totalComments = document.getElementById('totalComments');
        const uniqueComments = document.getElementById('uniqueComments');
        const totalReplies = document.getElementById('totalReplies');
        const batchId = document.getElementById('batchId');
        
        if (totalVideos) totalVideos.textContent = data.total_videos || 0;
        if (totalComments) totalComments.textContent = data.total_comments || 0;
        if (uniqueComments) uniqueComments.textContent = data.unique_comments || 0;
        if (totalReplies) totalReplies.textContent = data.total_replies || 0;
        if (batchId) batchId.textContent = data.batch_id || 'N/A';
        
        // Display videos
        const videosContainer = document.getElementById('videosContainer');
        if (videosContainer) {
            videosContainer.innerHTML = '';
            
            if (data.videos && data.videos.length > 0) {
                data.videos.forEach((videoData, index) => {
                    const videoCard = createVideoCard(videoData, index);
                    videosContainer.appendChild(videoCard);
                });
            }
        }
        
        showResults();
        
        // Scroll to results
        setTimeout(() => {
            if (results) {
                results.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        }, 500);
    }
    
    function createVideoCard(videoData, index) {
        const card = document.createElement('div');
        card.className = 'video-batch-card';
        card.style.animationDelay = `${index * 0.1}s`;
        
        const video = videoData.video_info || {};
        const comments = videoData.comments || [];
        
        card.innerHTML = `
            <div class="video-header">
                <img src="${video.thumbnail || ''}" alt="${video.title || 'Video'}" class="video-thumbnail-batch">
                <div class="video-header-content">
                    <h4>${video.title || 'Untitled Video'}</h4>
                    <p class="video-channel">by ${video.channel || 'Unknown Channel'}</p>
                    <div class="video-stats">
                        <span><i class="fas fa-eye"></i> ${video.view_count || 0} views</span>
                        <span><i class="fas fa-thumbs-up"></i> ${video.like_count || 0} likes</span>
                        <span><i class="fas fa-comment"></i> ${comments.length} comments fetched</span>
                    </div>
                </div>
            </div>
            <div class="comments-section">
                <h5>Comments Preview (${Math.min(comments.length, 3)} of ${comments.length})</h5>
                <div class="comments-list">
                    ${comments.slice(0, 3).map(comment => `
                        <div class="comment-item">
                            <div class="comment-author">${comment.author || 'Anonymous'}</div>
                            <div class="comment-text">${comment.text || ''}</div>
                            <div class="comment-meta">
                                <span><i class="fas fa-thumbs-up"></i> ${comment.likes || 0}</span>
                                <span><i class="fas fa-reply"></i> ${comment.reply_count || 0} replies</span>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
        
        return card;
    }
});
