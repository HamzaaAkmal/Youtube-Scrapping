from flask import Flask, render_template, request, jsonify
import os
import json
import uuid
import random
import string
from datetime import datetime
from googleapiclient.discovery import build
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

class YouTubeCommentFetcher:
    def __init__(self):
        self.api_key = os.getenv('YOUTUBE_API_KEY')
        if not self.api_key:
            raise ValueError("Please set YOUTUBE_API_KEY in .env file")

        self.youtube = build('youtube', 'v3', developerKey=self.api_key)

    def search_videos(self, query, max_results=10):
        """Search for multiple videos based on query"""
        try:
            search_response = self.youtube.search().list(
                q=query,
                part='id,snippet',
                maxResults=max_results,
                type='video',
                order='relevance'
            ).execute()

            videos = []
            for item in search_response['items']:
                video_data = {
                    'video_id': item['id']['videoId'],
                    'title': item['snippet']['title'],
                    'channel': item['snippet']['channelTitle'],
                    'description': item['snippet']['description'],
                    'published_at': item['snippet']['publishedAt'],
                    'thumbnail': item['snippet']['thumbnails']['high']['url'] if 'high' in item['snippet']['thumbnails'] else item['snippet']['thumbnails']['default']['url']
                }
                videos.append(video_data)

            return videos

        except Exception as e:
            print(f"Error searching videos: {e}")
            return []

    def get_comments(self, video_id, max_comments=100):
        """Fetch comments and replies from a video"""
        try:
            comments = []
            next_page_token = None

            while len(comments) < max_comments:
                request = self.youtube.commentThreads().list(
                    part='snippet,replies',
                    videoId=video_id,
                    maxResults=min(100, max_comments - len(comments)),
                    order='relevance',
                    pageToken=next_page_token
                )

                response = request.execute()

                for item in response['items']:
                    comment = item['snippet']['topLevelComment']['snippet']
                    comment_data = {
                        'author': comment['authorDisplayName'],
                        'text': comment['textDisplay'],
                        'likes': comment['likeCount'],
                        'published_at': comment['publishedAt'],
                        'author_profile': comment.get('authorProfileImageUrl', ''),
                        'replies': []
                    }

                    # Fetch replies if any
                    if item['snippet']['totalReplyCount'] > 0 and 'replies' in item:
                        for reply_item in item['replies']['comments']:
                            reply = reply_item['snippet']
                            reply_data = {
                                'author': reply['authorDisplayName'],
                                'text': reply['textDisplay'],
                                'likes': reply['likeCount'],
                                'published_at': reply['publishedAt'],
                                'author_profile': reply.get('authorProfileImageUrl', '')
                            }
                            comment_data['replies'].append(reply_data)

                    comments.append(comment_data)

                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break

            return comments

        except Exception as e:
            print(f"Error fetching comments: {e}")
            return []

    def get_unique_comments(self, videos_data):
        """Extract unique comments and replies from videos data"""
        unique_comments = {}
        total_comments = 0
        total_replies = 0

        for video in videos_data:
            for comment in video['comments']:
                comment_text = comment['text'].strip()
                if comment_text not in unique_comments:
                    unique_comments[comment_text] = {
                        'author': comment['author'],
                        'text': comment_text,
                        'likes': comment['likes'],
                        'published_at': comment['published_at'],
                        'author_profile': comment['author_profile'],
                        'video_title': video['video_info']['title'],
                        'replies': []
                    }
                    total_comments += 1

                # Add replies
                existing_replies = [r['text'] for r in unique_comments[comment_text]['replies']]
                for reply in comment['replies']:
                    reply_text = reply['text'].strip()
                    if reply_text not in existing_replies:
                        unique_comments[comment_text]['replies'].append({
                            'author': reply['author'],
                            'text': reply_text,
                            'likes': reply['likes'],
                            'published_at': reply['published_at'],
                            'author_profile': reply['author_profile']
                        })
                        total_replies += 1

        return list(unique_comments.values()), total_comments, total_replies

    def save_cleaned_data(self, query, unique_comments, total_comments, total_replies):
        """Save cleaned unique comments to JSON file"""
        try:
            # Create data directory if it doesn't exist
            os.makedirs('data', exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            batch_id = str(uuid.uuid4())[:8]

            cleaned_data = {
                'batch_id': batch_id,
                'query': query,
                'timestamp': datetime.now().isoformat(),
                'total_unique_comments': total_comments,
                'total_replies': total_replies,
                'unique_comments': unique_comments
            }

            filename = f"data/cleaned_unique_comments_{timestamp}_{batch_id}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(cleaned_data, f, indent=2, ensure_ascii=False)

            return filename

        except Exception as e:
            print(f"Error saving cleaned data: {e}")
            return None

    def save_batch_data(self, query, videos_data):
        """Save batch data to JSON database"""
        try:
            # Create data directory if it doesn't exist
            os.makedirs('data', exist_ok=True)

            # Generate unique ID for this batch
            batch_id = str(uuid.uuid4())[:8]
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

            batch_data = {
                'batch_id': batch_id,
                'query': query,
                'timestamp': datetime.now().isoformat(),
                'total_videos': len(videos_data),
                'videos': videos_data
            }

            filename = f"data/batch_{timestamp}_{batch_id}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(batch_data, f, indent=2, ensure_ascii=False)

            return filename, batch_data

        except Exception as e:
            print(f"Error saving batch data: {e}")
            return None, None

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/test')
def test():
    return jsonify({'status': 'ok', 'message': 'Flask app is working!'})

@app.route('/cleaner')
def cleaner():
    return render_template('cleaner.html')

@app.route('/clean-comments', methods=['POST'])
def clean_comments():
    """Clean and deduplicate comments from uploaded JSON file"""
    print("=== CLEAN COMMENTS ENDPOINT CALLED ===")
    try:
        data = request.get_json()
        print(f"Received data: {data}")
        
        file_path = data.get('file_path', '').strip()
        print(f"Original file path: {file_path}")
        
        if not file_path:
            return jsonify({'error': 'Please provide a file path!'}), 400
        
        # Normalize the path for Windows
        file_path = os.path.normpath(file_path)
        print(f"Normalized file path: {file_path}")
        
        # Convert relative path to absolute path if needed
        if not os.path.isabs(file_path):
            file_path = os.path.abspath(file_path)
            print(f"Converted to absolute path: {file_path}")
        
        # Check if file exists
        if not os.path.exists(file_path):
            print(f"File not found at: {file_path}")
            # Try to find the file in the data directory by filename only
            filename = os.path.basename(file_path)
            data_file_path = os.path.join(os.getcwd(), 'data', filename)
            data_file_path = os.path.normpath(data_file_path)
            print(f"Trying data directory: {data_file_path}")
            
            if os.path.exists(data_file_path):
                file_path = data_file_path
                print(f"Found file in data directory: {file_path}")
            else:
                print(f"File not found in data directory either: {data_file_path}")
                # List files in data directory for debugging
                data_dir = os.path.join(os.getcwd(), 'data')
                if os.path.exists(data_dir):
                    available_files = [f for f in os.listdir(data_dir) if f.endswith('.json')]
                    print(f"Available files in data directory: {available_files}")
                return jsonify({'error': f'File not found: {filename}. Please check the file path.'}), 404
            
        # Load the JSON file
        with open(file_path, 'r', encoding='utf-8') as f:
            file_data = json.load(f)
            
        print(f"Loaded file data keys: {list(file_data.keys()) if isinstance(file_data, dict) else 'Not a dict'}")
        
        # Extract comments from different file formats
        all_comments = []
        file_metadata = {}
        
        print(f"File data type: {type(file_data)}")
        print(f"File data keys: {list(file_data.keys()) if isinstance(file_data, dict) else 'Not a dict'}")
        
        # Handle batch files (with videos array)
        if 'videos' in file_data:
            print("Processing batch file format...")
            for video in file_data['videos']:
                if 'comments' in video:
                    all_comments.extend(video['comments'])
            file_metadata = {
                'file_type': 'batch',
                'original_query': file_data.get('query', 'Unknown'),
                'batch_id': file_data.get('batch_id', 'Unknown')
            }
        
        # Handle cleaned comments files (already processed format)
        elif 'unique_comments' in file_data:
            print("Processing cleaned comments file format...")
            all_comments = file_data['unique_comments']
            # Also include replies in the processing
            for comment in all_comments:
                if 'replies' in comment and comment['replies']:
                    all_comments.extend(comment['replies'])
            file_metadata = {
                'file_type': 'cleaned',
                'original_query': file_data.get('query', 'Unknown'),
                'batch_id': file_data.get('batch_id', 'Unknown'),
                'original_unique_count': file_data.get('total_unique_comments', 0),
                'original_replies_count': file_data.get('total_replies', 0)
            }
        
        # Handle direct comments array (legacy format)
        elif 'comments' in file_data:
            print("Processing direct comments array format...")
            all_comments = file_data['comments']
            file_metadata = {
                'file_type': 'direct',
                'original_query': file_data.get('query', 'Unknown')
            }
            
        # Handle direct array of comments
        elif isinstance(file_data, list):
            print("Processing direct array format...")
            all_comments = file_data
            file_metadata = {
                'file_type': 'array',
                'original_query': 'Unknown'
            }
            
        else:
            print(f"Unknown file format. Available keys: {list(file_data.keys()) if isinstance(file_data, dict) else 'Not a dict'}")
            return jsonify({'error': 'Unsupported file format. Expected batch, cleaned, or direct comments format.'}), 400
            
        print(f"Total comments found: {len(all_comments)}")
        print(f"File metadata: {file_metadata}")
        
        if not all_comments:
            return jsonify({'error': 'No comments found in the file!'}), 400
            
        # Clean and deduplicate comments
        fetcher = YouTubeCommentFetcher()
        
        # For cleaned files, we need to handle them differently since they don't have video_info structure
        if file_metadata.get('file_type') == 'cleaned':
            # Process cleaned comments directly without expecting video_info structure
            unique_comments_dict = {}
            total_comments = 0
            total_replies = 0
            
            for comment in all_comments:
                comment_text = comment['text'].strip()
                if comment_text not in unique_comments_dict:
                    # Create a clean comment entry
                    clean_comment = {
                        'author': comment.get('author', 'Unknown'),
                        'text': comment_text,
                        'likes': comment.get('likes', 0),
                        'published_at': comment.get('published_at', ''),
                        'author_profile': comment.get('author_profile', ''),
                        'video_title': comment.get('video_title', 'Unknown Video'),
                        'replies': []
                    }
                    
                    # Handle replies if they exist
                    if 'replies' in comment and comment['replies']:
                        existing_replies = []
                        for reply in comment['replies']:
                            reply_text = reply['text'].strip()
                            if reply_text not in existing_replies:
                                clean_comment['replies'].append({
                                    'author': reply.get('author', 'Unknown'),
                                    'text': reply_text,
                                    'likes': reply.get('likes', 0),
                                    'published_at': reply.get('published_at', ''),
                                    'author_profile': reply.get('author_profile', '')
                                })
                                existing_replies.append(reply_text)
                                total_replies += 1
                    
                    unique_comments_dict[comment_text] = clean_comment
                    total_comments += 1
            
            unique_comments = list(unique_comments_dict.values())
            unique_count = total_comments
            
        else:
            # Use the original method for batch files and other formats
            unique_comments, unique_count, total_replies = fetcher.get_unique_comments([{'comments': all_comments, 'video_info': {'title': 'Multiple Videos'}}])
        
        print(f"After deduplication: {unique_count} unique comments, {total_replies} replies")
        
        # Create comments directory if it doesn't exist
        comments_dir = 'comments'
        if not os.path.exists(comments_dir):
            os.makedirs(comments_dir)
            
        # Generate filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        random_id = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
        filename = f'final_cleaned_comments_{timestamp}_{random_id}.json'
        filepath = os.path.join(comments_dir, filename)
        
        # Save cleaned comments
        cleaned_data = {
            'metadata': {
                'original_file': os.path.basename(file_path),
                'original_file_type': file_metadata.get('file_type', 'unknown'),
                'original_query': file_metadata.get('original_query', 'Unknown'),
                'original_batch_id': file_metadata.get('batch_id', 'Unknown'),
                'total_original_comments': len(all_comments),
                'unique_comments_count': unique_count,
                'total_replies': total_replies,
                'duplicates_removed': len(all_comments) - unique_count,
                'cleaning_timestamp': datetime.now().isoformat(),
                'file_id': random_id,
                'previous_unique_count': file_metadata.get('original_unique_count'),
                'previous_replies_count': file_metadata.get('original_replies_count')
            },
            'comments': unique_comments
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
            
        print(f"Saved cleaned comments to: {filepath}")
        
        result = {
            'success': True,
            'original_file': os.path.basename(file_path),
            'file_type': file_metadata.get('file_type', 'unknown'),
            'original_query': file_metadata.get('original_query', 'Unknown'),
            'original_count': len(all_comments),
            'unique_count': unique_count,
            'duplicates_removed': len(all_comments) - unique_count,
            'total_replies': total_replies,
            'saved_to': filename,
            'file_path': filepath,
            'comments_preview': unique_comments[:5],  # First 5 comments for preview
            'previous_processing': {
                'was_already_cleaned': file_metadata.get('file_type') == 'cleaned',
                'previous_unique_count': file_metadata.get('original_unique_count'),
                'previous_replies_count': file_metadata.get('original_replies_count')
            }
        }
        
        return jsonify(result)
        
    except Exception as e:
        print(f"Error in clean_comments: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/list-files')
def list_files():
    """List all JSON files in data directory"""
    try:
        files = []
        data_dir = os.path.join(os.getcwd(), 'data')
        
        print(f"Looking for files in: {data_dir}")
        
        if os.path.exists(data_dir):
            for filename in os.listdir(data_dir):
                if filename.endswith('.json'):
                    filepath = os.path.join(data_dir, filename)
                    abs_filepath = os.path.normpath(filepath)  # Normalize path for Windows
                    file_size = os.path.getsize(filepath)
                    file_modified = datetime.fromtimestamp(os.path.getmtime(filepath))
                    
                    print(f"Found file: {filename} at {abs_filepath}")
                    
                    files.append({
                        'name': filename,
                        'path': abs_filepath,  # Use normalized absolute path
                        'relative_path': os.path.join('data', filename),  # Keep relative path for display
                        'size': file_size,
                        'modified': file_modified.isoformat(),
                        'size_human': f"{file_size / 1024:.1f} KB" if file_size < 1024*1024 else f"{file_size / (1024*1024):.1f} MB"
                    })
        
        print(f"Total files found: {len(files)}")
        
        # Sort by modification time (newest first)
        files.sort(key=lambda x: x['modified'], reverse=True)
        
        return jsonify({'files': files})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/search', methods=['POST'])
def search():
    print("=== SEARCH ENDPOINT CALLED ===")
    try:
        data = request.get_json()
        print(f"Received data: {data}")
        query = data.get('query', '').strip()
        num_videos = int(data.get('num_videos', 10))
        
        print(f"Query: {query}, Num videos: {num_videos}")

        if not query:
            print("ERROR: No query provided")
            return jsonify({'error': 'Please enter a valid query!'}), 400

        if num_videos < 1 or num_videos > 20:
            print(f"ERROR: Invalid num_videos: {num_videos}")
            return jsonify({'error': 'Number of videos must be between 1 and 20!'}), 400

        print("Creating YouTubeCommentFetcher...")
        fetcher = YouTubeCommentFetcher()

        print(f"Searching for videos with query: {query}")
        # Search for multiple videos
        videos = fetcher.search_videos(query, max_results=num_videos)

        if not videos:
            return jsonify({'error': 'No videos found for this query!'}), 404

        # Fetch comments for each video, aiming for at least 1000 total comments
        videos_with_comments = []
        total_comments = 0
        max_comments_per_video = 100  # Increased from 25

        for i, video in enumerate(videos):
            print(f"Fetching comments for video {i+1}/{len(videos)}: {video['title'][:50]}...")
            comments = fetcher.get_comments(video['video_id'], max_comments=max_comments_per_video)
            video_data = {
                'video_info': video,
                'comments': comments,
                'comment_count': len(comments)
            }
            videos_with_comments.append(video_data)
            total_comments += len(comments)

        # If we don't have enough comments, try to fetch from more videos
        additional_videos_needed = 0
        while total_comments < 1000 and additional_videos_needed < 10:  # Max 10 additional videos
            additional_videos_needed += 1
            more_videos = fetcher.search_videos(query, max_results=5)  # Get 5 more videos
            
            for video in more_videos:
                if any(v['video_info']['video_id'] == video['video_id'] for v in videos_with_comments):
                    continue  # Skip if already processed
                
                print(f"Fetching additional comments from video: {video['title'][:50]}...")
                comments = fetcher.get_comments(video['video_id'], max_comments=max_comments_per_video)
                if comments:  # Only add if there are comments
                    video_data = {
                        'video_info': video,
                        'comments': comments,
                        'comment_count': len(comments)
                    }
                    videos_with_comments.append(video_data)
                    total_comments += len(comments)
                    
                    if total_comments >= 1000:
                        break

        # Extract unique comments
        unique_comments, unique_count, total_replies = fetcher.get_unique_comments(videos_with_comments)

        # Save cleaned unique comments
        cleaned_filename = fetcher.save_cleaned_data(query, unique_comments, unique_count, total_replies)

        # Save batch data
        filename, batch_data = fetcher.save_batch_data(query, videos_with_comments)

        result = {
            'search_query': query,
            'batch_id': batch_data['batch_id'] if batch_data else None,
            'total_videos': len(videos_with_comments),
            'total_comments': total_comments,
            'unique_comments': unique_count,
            'total_replies': total_replies,
            'videos': videos_with_comments,
            'saved_to': filename,
            'cleaned_saved_to': cleaned_filename
        }

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/batch/<batch_id>')
def get_batch(batch_id):
    """Get batch data by ID"""
    try:
        import glob
        batch_files = glob.glob(f'data/batch_*_{batch_id}.json')

        if not batch_files:
            return jsonify({'error': 'Batch not found!'}), 404

        with open(batch_files[0], 'r', encoding='utf-8') as f:
            batch_data = json.load(f)

        return jsonify(batch_data)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/batches')
def list_batches():
    """List all saved batches"""
    try:
        import glob
        batch_files = glob.glob('data/batch_*.json')

        batches = []
        for file_path in batch_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    batch_data = json.load(f)
                    batches.append({
                        'batch_id': batch_data['batch_id'],
                        'query': batch_data['query'],
                        'timestamp': batch_data['timestamp'],
                        'total_videos': batch_data['total_videos'],
                        'file': os.path.basename(file_path)
                    })
            except:
                continue

        # Sort by timestamp (newest first)
        batches.sort(key=lambda x: x['timestamp'], reverse=True)

        return jsonify({'batches': batches})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
