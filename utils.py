"""
Utility functions for the YouTube Downloader Bot
"""

import re
import os
import logging
from urllib.parse import urlparse
from config import YOUTUBE_DOMAINS

logger = logging.getLogger(__name__)

def is_youtube_url(url: str) -> bool:
    """Check if URL is a valid YouTube URL"""
    try:
        parsed_url = urlparse(url.strip())
        domain = parsed_url.netloc.lower()
        
        # Remove 'www.' prefix if present
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Check if domain is in supported YouTube domains
        if domain in YOUTUBE_DOMAINS or domain.startswith('www.') and domain[4:] in YOUTUBE_DOMAINS:
            # Additional validation for YouTube URL patterns
            if 'youtube.com' in domain:
                return 'watch?v=' in url or 'embed/' in url or 'v/' in url
            elif 'youtu.be' in domain:
                return len(parsed_url.path) > 1  # Should have video ID in path
            elif 'music.youtube.com' in domain:
                return 'watch?v=' in url
        
        return False
        
    except Exception as e:
        logger.error(f"Error validating YouTube URL: {e}")
        return False

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe file system operations"""
    # Remove or replace invalid characters
    invalid_chars = r'[<>:"/\\|?*]'
    filename = re.sub(invalid_chars, '_', filename)
    
    # Remove leading/trailing spaces and dots
    filename = filename.strip(' .')
    
    # Limit filename length
    if len(filename) > 200:
        name, ext = os.path.splitext(filename)
        filename = name[:195] + ext
    
    # Ensure filename is not empty
    if not filename:
        filename = "video"
    
    return filename

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB"]
    size = size_bytes
    i = 0
    
    while size >= 1024 and i < len(size_names) - 1:
        size /= 1024.0
        i += 1
    
    return f"{size:.1f} {size_names[i]}"

def extract_video_id(url: str) -> str:
    """Extract video ID from YouTube URL"""
    try:
        # Patterns for different YouTube URL formats
        patterns = [
            r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
            r'(?:embed\/)([0-9A-Za-z_-]{11})',
            r'(?:v\/)([0-9A-Za-z_-]{11})',
            r'youtu\.be\/([0-9A-Za-z_-]{11})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return ""
        
    except Exception as e:
        logger.error(f"Error extracting video ID: {e}")
        return ""

def is_valid_video_duration(duration: int) -> bool:
    """Check if video duration is within acceptable limits"""
    if duration <= 0:
        return False
    
    # Maximum 2 hours
    max_duration = 2 * 60 * 60  # 2 hours in seconds
    return duration <= max_duration

def get_safe_filename(title: str, video_id: str = "") -> str:
    """Generate a safe filename from video title and ID"""
    # Clean the title
    safe_title = sanitize_filename(title)
    
    # If title is too short or empty, use video ID
    if len(safe_title) < 3 and video_id:
        safe_title = f"video_{video_id}"
    
    # Ensure .mp4 extension
    if not safe_title.lower().endswith('.mp4'):
        safe_title += '.mp4'
    
    return safe_title

def format_duration(seconds: int) -> str:
    """Format duration in MM:SS or HH:MM:SS format"""
    if seconds < 3600:  # Less than 1 hour
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes}:{secs:02d}"
    else:  # 1 hour or more
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        return f"{hours}:{minutes:02d}:{secs:02d}"

def clean_text(text: str) -> str:
    """Clean text for safe display in Telegram messages"""
    if not text:
        return ""
    
    # Remove or replace problematic characters
    text = text.replace('\n', ' ').replace('\r', ' ')
    text = re.sub(r'\s+', ' ', text)  # Replace multiple spaces with single space
    text = text.strip()
    
    # Limit text length for Telegram
    if len(text) > 100:
        text = text[:97] + "..."
    
    return text
