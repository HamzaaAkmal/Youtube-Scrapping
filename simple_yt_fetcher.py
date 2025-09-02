import os
import json
from googleapiclient.discovery import build
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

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
                'published_at': item['snippet']['publishedAt']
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
                        'published_at': comment['publishedAt']
                    })

                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break

            return comments

        except Exception as e:
            print(f"Error fetching comments: {e}")
            return []

    def save_to_json(self, data, filename):
        """Save data to JSON file"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"Data saved to {filename}")
        except Exception as e:
            print(f"Error saving to file: {e}")

def main():
    # Initialize the fetcher
    fetcher = YouTubeCommentFetcher()

    # Get user query
    query = input("Enter your YouTube search query: ").strip()

    if not query:
        print("Please enter a valid query!")
        return

    print(f"\n🔍 Searching YouTube for: '{query}'")

    # Search for video
    video = fetcher.search_video(query)

    if not video:
        print("❌ No videos found for this query!")
        return

    print("\n✅ Found video:")
    print(f"📺 Title: {video['title']}")
    print(f"👤 Channel: {video['channel']}")
    print(f"🆔 Video ID: {video['video_id']}")
    print(f"📅 Published: {video['published_at']}")

    # Fetch comments
    print("\n💬 Fetching comments...")
    comments = fetcher.get_comments(video['video_id'], max_comments=50)

    if not comments:
        print("❌ No comments found or comments are disabled!")
        return

    print(f"✅ Found {len(comments)} comments")

    # Prepare data for JSON
    result_data = {
        'search_query': query,
        'video_info': video,
        'total_comments': len(comments),
        'comments': comments
    }

    # Save to JSON
    filename = f"youtube_comments_{query.replace(' ', '_')}.json"
    fetcher.save_to_json(result_data, filename)

    # Display sample comments
    print("\n📝 Sample Comments:")
    print("=" * 60)
    for i, comment in enumerate(comments[:5], 1):
        print(f"{i}. {comment['author']}:")
        print(f"   💬 {comment['text'][:150]}{'...' if len(comment['text']) > 150 else ''}")
        print(f"   👍 Likes: {comment['likes']}")
        print("-" * 40)

    print(f"\n📄 Full results saved to: {filename}")

if __name__ == "__main__":
    main()
