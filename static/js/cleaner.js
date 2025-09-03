// YouTube Comment Cleaner JavaScript
document.addEventListener('DOMContentLoaded', function() {
    const filePathInput = document.getElementById('filePathInput');
    const browseBtn = document.getElementById('browseBtn');
    const cleanBtn = document.getElementById('cleanBtn');
    const loading = document.getElementById('loading');
    const results = document.getElementById('results');
    const errorDiv = document.getElementById('error');
    const errorText = document.getElementById('errorText');
    const filesList = document.getElementById('filesList');

    // Load available files on page load
    loadAvailableFiles();

    // Event listeners
    cleanBtn.addEventListener('click', performCleaning);
    browseBtn.addEventListener('click', toggleFilesList);
    filePathInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            performCleaning();
        }
    });

    async function loadAvailableFiles() {
        try {
            const response = await fetch('/list-files');
            const data = await response.json();

            if (data.files && data.files.length > 0) {
                displayFilesList(data.files);
            } else {
                filesList.innerHTML = '<div class="no-files">No JSON files found in data directory</div>';
            }
        } catch (error) {
            console.error('Error loading files:', error);
            filesList.innerHTML = '<div class="error-files">Error loading files</div>';
        }
    }

    function displayFilesList(files) {
        filesList.innerHTML = '';
        
        if (files.length === 0) {
            filesList.innerHTML = '<div class="no-files">No JSON files found in data directory</div>';
            return;
        }
        
        files.forEach(file => {
            const fileItem = document.createElement('div');
            fileItem.className = 'file-item';
            fileItem.innerHTML = `
                <div class="file-info">
                    <div class="file-name">
                        <i class="fas fa-file-code"></i>
                        ${file.name}
                    </div>
                    <div class="file-path">
                        <small><i class="fas fa-folder"></i> ${file.relative_path || file.path}</small>
                    </div>
                    <div class="file-meta">
                        <span class="file-size">${file.size_human}</span>
                        <span class="file-date">${new Date(file.modified).toLocaleDateString()}</span>
                    </div>
                </div>
                <button class="select-file-btn" onclick="selectFile('${file.path.replace(/\\/g, '\\\\')}')">
                    <i class="fas fa-check"></i>
                    Select
                </button>
            `;
            filesList.appendChild(fileItem);
        });
    }

    // Make selectFile function global
    window.selectFile = function(filePath) {
        console.log('Selecting file:', filePath);
        filePathInput.value = filePath;
        hideFilesList();
        
        // Show the selected file in the input
        const fileName = filePath.split('\\').pop().split('/').pop(); // Handle both \ and / separators
        console.log('File name extracted:', fileName);
    };

    function toggleFilesList() {
        const isVisible = filesList.style.display !== 'none';
        if (isVisible) {
            hideFilesList();
        } else {
            showFilesList();
        }
    }

    function showFilesList() {
        filesList.style.display = 'block';
        browseBtn.innerHTML = '<i class="fas fa-times"></i> Close';
    }

    function hideFilesList() {
        filesList.style.display = 'none';
        browseBtn.innerHTML = '<i class="fas fa-folder-open"></i> Browse Files';
    }

    async function performCleaning() {
        const filePath = filePathInput.value.trim();
        
        console.log('Starting cleaning process...');
        console.log('File path:', filePath);

        if (!filePath) {
            showError('Please enter a file path or select a file from the list!');
            return;
        }

        // Show loading state
        showLoading();
        hideResults();
        hideError();

        try {
            console.log('Sending clean request...');
            const response = await fetch('/clean-comments', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    file_path: filePath
                })
            });

            console.log('Response status:', response.status);
            const data = await response.json();
            console.log('Response data:', data);

            if (!response.ok) {
                throw new Error(data.error || 'Cleaning failed');
            }

            displayResults(data);
        } catch (error) {
            console.error('Error during cleaning:', error);
            showError(error.message);
        } finally {
            hideLoading();
        }
    }

    function displayResults(data) {
        // Update summary stats
        document.getElementById('originalCount').textContent = data.original_count || 0;
        document.getElementById('uniqueCount').textContent = data.unique_count || 0;
        document.getElementById('duplicatesRemoved').textContent = data.duplicates_removed || 0;
        document.getElementById('totalReplies').textContent = data.total_replies || 0;

        // Update file info
        document.getElementById('originalFile').textContent = data.original_file || '-';
        document.getElementById('cleanedFile').textContent = data.saved_to || '-';
        document.getElementById('filePath').textContent = data.file_path || '-';

        // Clear and rebuild additional information
        const fileInfoContainer = document.querySelector('.file-info');
        // Remove any previously added dynamic info items
        const dynamicItems = fileInfoContainer.querySelectorAll('.info-item:not(.static)');
        dynamicItems.forEach(item => item.remove());
        
        // Add file type information
        if (data.file_type) {
            const fileTypeInfo = document.createElement('div');
            fileTypeInfo.className = 'info-item dynamic';
            fileTypeInfo.innerHTML = `<strong>File Type:</strong> <span>${data.file_type} format</span>`;
            fileInfoContainer.appendChild(fileTypeInfo);
        }
        
        // Add original query information
        if (data.original_query && data.original_query !== 'Unknown') {
            const queryInfo = document.createElement('div');
            queryInfo.className = 'info-item dynamic';
            queryInfo.innerHTML = `<strong>Original Query:</strong> <span>${data.original_query}</span>`;
            fileInfoContainer.appendChild(queryInfo);
        }
        
        // Add previous processing information if file was already cleaned
        if (data.previous_processing && data.previous_processing.was_already_cleaned) {
            const previousInfo = document.createElement('div');
            previousInfo.className = 'info-item warning dynamic';
            previousInfo.innerHTML = `
                <strong>Note:</strong> 
                <span>This file was already cleaned. Previous stats: ${data.previous_processing.previous_unique_count} unique comments, ${data.previous_processing.previous_replies_count} replies</span>
            `;
            fileInfoContainer.appendChild(previousInfo);
        }

        // Display comments preview
        displayCommentsPreview(data.comments_preview || []);

        showResults();

        // Scroll to results
        setTimeout(() => {
            results.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 500);
    }

    function displayCommentsPreview(comments) {
        const container = document.getElementById('commentsPreview');
        container.innerHTML = '';

        if (comments.length === 0) {
            container.innerHTML = '<div class="no-comments">No comments to preview</div>';
            return;
        }

        comments.forEach((comment, index) => {
            const commentElement = document.createElement('div');
            commentElement.className = 'comment-preview-item';
            commentElement.innerHTML = `
                <div class="comment-header">
                    <div class="comment-author">
                        <i class="fas fa-user"></i>
                        ${comment.author || 'Anonymous'}
                    </div>
                    <div class="comment-meta">
                        <span><i class="fas fa-thumbs-up"></i> ${comment.likes || 0}</span>
                        <span><i class="fas fa-reply"></i> ${comment.reply_count || 0} replies</span>
                    </div>
                </div>
                <div class="comment-text">
                    ${comment.text || ''}
                </div>
                ${comment.published_at ? `<div class="comment-date">
                    <i class="fas fa-clock"></i> ${new Date(comment.published_at).toLocaleDateString()}
                </div>` : ''}
            `;
            container.appendChild(commentElement);
        });
    }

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
});
