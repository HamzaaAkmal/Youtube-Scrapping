# YouTube Comment Fetcher - Flask Web App

A beautiful, modern web application for searching YouTube videos and fetching their comments with an adorable mobile-first UI.

## Features

- 🎨 Modern, mobile-first design with adorable UI
- 🔍 Search YouTube videos by query
- 💬 Fetch and display video comments
- 📱 Responsive design that works on all devices
- ⚡ Fast and smooth user experience
- 🎯 Clean, intuitive interface

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up YouTube API

1. Go to [Google Developers Console](https://console.developers.google.com/)
2. Create a new project or select an existing one
3. Enable the YouTube Data API v3
4. Create credentials (API Key)
5. Copy `.env.example` to `.env` and add your API key:

```bash
cp .env.example .env
```

Edit the `.env` file and replace `your_youtube_api_key_here` with your actual API key.

### 3. Run the Application

```bash
python app.py
```

The application will start at `http://localhost:5000`

## Usage

1. Open your browser and go to `http://localhost:5000`
2. Enter a search query in the search box
3. Click the "Search" button or press Enter
4. View the video information and comments

## Project Structure

```
.
├── app.py                 # Flask application
├── simple_yt_fetcher.py   # Original script (CLI version)
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── templates/
│   └── index.html        # Main HTML template
└── static/
    ├── css/
    │   └── style.css     # Modern CSS styles
    └── js/
        └── script.js     # JavaScript functionality
```

## Design Features

- **Mobile-First**: Optimized for mobile devices first
- **Modern UI**: Clean, contemporary design
- **Adorable Elements**: Cute animations and interactions
- **25px Border Radius**: Rounded corners throughout
- **Responsive**: Works perfectly on desktop, tablet, and mobile
- **Smooth Animations**: Engaging user experience
- **Gradient Accents**: Beautiful color schemes

## API Requirements

This application requires a YouTube Data API v3 key. The API has daily quotas, so be mindful of usage limits.

## Technologies Used

- **Backend**: Flask (Python)
- **Frontend**: HTML5, CSS3, JavaScript
- **API**: YouTube Data API v3
- **Styling**: Custom CSS with modern features
- **Fonts**: Google Fonts (Poppins)
- **Icons**: Font Awesome

## Contributing

Feel free to contribute to this project by:
- Reporting bugs
- Suggesting new features
- Improving the UI/UX
- Adding new functionality

## License

This project is open source and available under the MIT License.
