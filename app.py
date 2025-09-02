from flask import Flask, render_template, request, jsonify
import os
import json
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

    def search_video(self, query):
        """Search for the most relevant video based on query"""
        try:
            search_response = self.youtube.search().list(
                q=query,
                part='id,snippet',
                maxResults=1,
                type='video',
                order='relevance'
            ).execute()

            if not search_response['items']:
                return None

            item = search_response['items'][0]
            return {
                'video_id': item['id']['videoId'],
                'title': item['snippet']['title'],
                'channel': item['snippet']['channelTitle'],
                'description': item['snippet']['description'],
                'published_at': item['snippet']['publishedAt'],
                'thumbnail': item['snippet']['thumbnails']['high']['url']
            }

        except Exception as e:
            print(f"Error searching video: {e}")
            return None

    def get_comments(self, video_id, max_comments=50):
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

        # Search for video
        video = fetcher.search_video(query)

        if not video:
            return jsonify({'error': 'No videos found for this query!'}), 404

        # Fetch comments
        comments = fetcher.get_comments(video['video_id'], max_comments=50)

        result = {
            'search_query': query,
            'video_info': video,
            'total_comments': len(comments),
            'comments': comments
        }

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
