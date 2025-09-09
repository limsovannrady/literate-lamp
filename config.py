"""
Configuration settings for the YouTube Downloader Bot
"""

import os
import tempfile

# Bot configuration
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
SESSION_SECRET = os.getenv('SESSION_SECRET', 'default-session-secret-key')

# File size limits (Telegram allows up to 2GB for premium users)
MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024  # 2GB in bytes

# Download directory
DOWNLOAD_DIR = os.path.join(tempfile.gettempdir(), 'youtube_downloads')

# Rate limiting settings
RATE_LIMIT_WINDOW = 60  # Time window in seconds
RATE_LIMIT_MAX_REQUESTS = 5  # Maximum requests per window

# Video settings
MAX_VIDEO_DURATION = 3600  # Maximum video duration in seconds (1 hour)
PREFERRED_QUALITY = 720  # Preferred video quality (height in pixels)

# Logging configuration
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# Supported YouTube domains
YOUTUBE_DOMAINS = [
    'youtube.com',
    'www.youtube.com',
    'm.youtube.com',
    'youtu.be',
    'music.youtube.com'
]
