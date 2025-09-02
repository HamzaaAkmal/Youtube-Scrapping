from flask import Flask, render_template, request, jsonify
import os
import json
import uuid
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

    def get_comments(self, video_id, max_comments=25):
        """Fetch comments from a video"""
        try:
            comments = []
            next_page_token = None

            while len(comments) < max_comments:
                request = self.youtube.commentThreads().list(
                    part='snippet',
                    videoId=video_id,
                    maxResults=min(100, max_comments - len(comments)),
                    order='relevance',
                    pageToken=next_page_token
                )

                response = request.execute()

                for item in response['items']:
                    comment = item['snippet']['topLevelComment']['snippet']
                    comments.append({
                        'author': comment['authorDisplayName'],
                        'text': comment['textDisplay'],
                        'likes': comment['likeCount'],
                        'published_at': comment['publishedAt'],
                        'author_profile': comment.get('authorProfileImageUrl', '')
                    })

                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break

            return comments

        except Exception as e:
            print(f"Error fetching comments: {e}")
            return []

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

@app.route('/search', methods=['POST'])
def search():
    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        num_videos = int(data.get('num_videos', 10))

        if not query:
            return jsonify({'error': 'Please enter a valid query!'}), 400

        if num_videos < 1 or num_videos > 20:
            return jsonify({'error': 'Number of videos must be between 1 and 20!'}), 400

        fetcher = YouTubeCommentFetcher()

        # Search for multiple videos
        videos = fetcher.search_videos(query, max_results=num_videos)

        if not videos:
            return jsonify({'error': 'No videos found for this query!'}), 404

        # Fetch comments for each video
        videos_with_comments = []
        total_comments = 0

        for i, video in enumerate(videos):
            print(f"Fetching comments for video {i+1}/{len(videos)}: {video['title'][:50]}...")
            comments = fetcher.get_comments(video['video_id'], max_comments=25)
            video_data = {
                'video_info': video,
                'comments': comments,
                'comment_count': len(comments)
            }
            videos_with_comments.append(video_data)
            total_comments += len(comments)

        # Save batch data
        filename, batch_data = fetcher.save_batch_data(query, videos_with_comments)

        result = {
            'search_query': query,
            'batch_id': batch_data['batch_id'] if batch_data else None,
            'total_videos': len(videos_with_comments),
            'total_comments': total_comments,
            'videos': videos_with_comments,
            'saved_to': filename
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
