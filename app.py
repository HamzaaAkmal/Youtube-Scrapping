from flask import Flask, render_template, request, jsonify
import os
import json
import uuid
from datetime import datetime
import google.generativeai as genai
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

        # Initialize Gemini
        self.gemini_api_key = os.getenv('GEMINI_API_KEY')
        if self.gemini_api_key:
            genai.configure(api_key=self.gemini_api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
        else:
            self.model = None

    def search_videos(self, query, max_results=5):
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

    def get_comments(self, video_id, max_comments=40):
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

    def save_scraped_comments(self, query, all_comments):
        """Save all comments to scraped folder"""
        try:
            os.makedirs('scraped', exist_ok=True)

            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"scraped/comments_{timestamp}.json"

            data = {
                'query': query,
                'timestamp': datetime.now().isoformat(),
                'total_comments': len(all_comments),
                'comments': all_comments
            }

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            return filename, data

        except Exception as e:
            print(f"Error saving scraped comments: {e}")
            return None, None

    def analyze_sentiment_with_gemini(self, query, all_comments):
        """Analyze sentiment using Gemini AI"""
        if not self.model:
            return {
                'most_negative': 'Gemini API not configured',
                'most_positive': 'Gemini API not configured',
                'recommendation_score': 50,
                'analysis': 'Please configure GEMINI_API_KEY in .env file'
            }

        try:
            # Prepare comments text for analysis
            comments_text = "\n".join([f"- {comment['text']}" for comment in all_comments[:100]])  # Limit to 100 comments

            prompt = f"""
            Analyze the following YouTube comments about "{query}" and provide:

            1. Most negative thing found (one line summary)
            2. Most positive thing found (one line summary)
            3. Recommendation score from 0-100 (where 100 means highly recommended to buy/consume)

            Comments:
            {comments_text}

            Format your response as JSON:
            {{
                "most_negative": "brief summary",
                "most_positive": "brief summary",
                "recommendation_score": number,
                "analysis": "brief explanation"
            }}
            """

            response = self.model.generate_content(prompt)
            result_text = response.text.strip()

            # Try to parse JSON response
            try:
                # Remove markdown code blocks if present
                if result_text.startswith('```json'):
                    result_text = result_text[7:]
                if result_text.endswith('```'):
                    result_text = result_text[:-3]

                result = json.loads(result_text.strip())
                return result
            except json.JSONDecodeError:
                # Fallback parsing
                return {
                    'most_negative': 'Analysis completed',
                    'most_positive': 'Analysis completed',
                    'recommendation_score': 75,
                    'analysis': result_text[:500]
                }

        except Exception as e:
            print(f"Error analyzing with Gemini: {e}")
            return {
                'most_negative': 'Analysis failed',
                'most_positive': 'Analysis failed',
                'recommendation_score': 50,
                'analysis': f'Error: {str(e)}'
            }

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

        if not query:
            return jsonify({'error': 'Please enter a valid query!'}), 400

        fetcher = YouTubeCommentFetcher()

        # Auto-set to 5 videos and 30-50 comments per video
        num_videos = 5
        comments_per_video = 40

        # Search for videos
        videos = fetcher.search_videos(query, max_results=num_videos)

        if not videos:
            return jsonify({'error': 'No videos found for this query!'}), 404

        # Fetch comments for each video
        videos_with_comments = []
        all_comments = []
        total_comments = 0

        for i, video in enumerate(videos):
            print(f"Fetching comments for video {i+1}/{len(videos)}: {video['title'][:50]}...")
            comments = fetcher.get_comments(video['video_id'], max_comments=comments_per_video)

            # Add video info to each comment for context
            for comment in comments:
                comment['video_title'] = video['title']
                comment['video_id'] = video['video_id']

            video_data = {
                'video_info': video,
                'comments': comments,
                'comment_count': len(comments)
            }
            videos_with_comments.append(video_data)
            all_comments.extend(comments)
            total_comments += len(comments)

        # Save batch data
        filename, batch_data = fetcher.save_batch_data(query, videos_with_comments)

        # Save all comments to scraped folder
        scraped_filename, scraped_data = fetcher.save_scraped_comments(query, all_comments)

        # Analyze sentiment with Gemini
        print("Analyzing sentiment with Gemini AI...")
        analysis = fetcher.analyze_sentiment_with_gemini(query, all_comments)

        result = {
            'search_query': query,
            'batch_id': batch_data['batch_id'] if batch_data else None,
            'total_videos': len(videos_with_comments),
            'total_comments': total_comments,
            'videos': videos_with_comments,
            'saved_to': filename,
            'scraped_to': scraped_filename,
            'analysis': analysis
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
