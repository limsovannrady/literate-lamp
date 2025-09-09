"""
YouTube video downloader using yt-dlp
"""

import asyncio
import logging
import os
import tempfile
import yt_dlp
from typing import Optional, Dict, Any
from config import DOWNLOAD_DIR, MAX_FILE_SIZE

logger = logging.getLogger(__name__)

class YouTubeDownloader:
    def __init__(self):
        self.download_dir = DOWNLOAD_DIR
        os.makedirs(self.download_dir, exist_ok=True)
    
    async def get_video_info(self, url: str) -> Optional[Dict[str, Any]]:
        """Get video information without downloading"""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
            }
            
            def extract_info():
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    return ydl.extract_info(url, download=False)
            
            # Run in executor to avoid blocking
            loop = asyncio.get_event_loop()
            info = await loop.run_in_executor(None, extract_info)
            
            return info
            
        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            return None
    
    async def download_video(self, url: str) -> Optional[str]:
        """Download audio and return file path"""
        try:
            # Create temporary filename
            temp_filename = f"audio_{int(asyncio.get_event_loop().time())}"
            output_path = os.path.join(self.download_dir, temp_filename)
            
            ydl_opts = {
                'format': 'bestaudio/best',  # Download best audio
                'outtmpl': f'{output_path}.%(ext)s',
                'quiet': True,
                'no_warnings': True,
                'extractaudio': True,
                'audioformat': 'mp3',
                'embed_subs': False,
                'writesubtitles': False,
                'writeautomaticsub': False,
                'ignoreerrors': True,
                'no_check_certificate': True,
                'prefer_ffmpeg': True,
                'keepvideo': False,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '320',
                }]
            }
            
            def download():
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                    
                    # Find the downloaded audio file
                    for ext in ['mp3', 'm4a', 'wav', 'ogg']:
                        potential_path = f"{output_path}.{ext}"
                        if os.path.exists(potential_path):
                            return potential_path
                    return None
            
            # Run download in executor
            loop = asyncio.get_event_loop()
            file_path = await loop.run_in_executor(None, download)
            
            # Verify file exists and has reasonable size
            if file_path and os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                if file_size > 0 and file_size <= MAX_FILE_SIZE:
                    logger.info(f"Successfully downloaded audio: {file_path} ({file_size} bytes)")
                    return file_path
                else:
                    logger.warning(f"Downloaded file size invalid: {file_size}")
                    if os.path.exists(file_path):
                        os.remove(file_path)
            
            return None
            
        except Exception as e:
            logger.error(f"Error downloading video: {e}")
            return None
    
    def cleanup_old_files(self):
        """Clean up old temporary files"""
        try:
            import time
            current_time = time.time()
            
            for filename in os.listdir(self.download_dir):
                file_path = os.path.join(self.download_dir, filename)
                if os.path.isfile(file_path):
                    # Delete files older than 1 hour
                    if current_time - os.path.getctime(file_path) > 3600:
                        os.remove(file_path)
                        logger.info(f"Cleaned up old file: {filename}")
                        
        except Exception as e:
            logger.error(f"Error cleaning up files: {e}")
