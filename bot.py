"""
Telegram YouTube Downloader Bot
Modern async implementation using python-telegram-bot v20+
"""

import asyncio
import logging
import os
import time
import pytz
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext
from telegram.constants import ChatAction
from youtube_downloader import YouTubeDownloader
from utils import is_youtube_url, format_file_size, sanitize_filename
from config import MAX_FILE_SIZE, RATE_LIMIT_WINDOW, RATE_LIMIT_MAX_REQUESTS

# Set default timezone to UTC to avoid APScheduler issues
os.environ.setdefault('TZ', 'UTC')

logger = logging.getLogger(__name__)

class YouTubeDownloaderBot:
    # Class variable to store cloned bot instances
    cloned_instances = {}
    
    def __init__(self, token: str):
        self.token = token
        self.downloader = YouTubeDownloader()
        self.user_requests = {}  # For rate limiting
        self.application = None
        
    def start(self):
        """Start the bot using the modern Application pattern"""
        try:
            # Create application without job queue to avoid timezone issues
            self.application = (
                Application.builder()
                .token(self.token)
                .job_queue(None)  # Disable job queue to avoid APScheduler timezone issues
                .build()
            )
            
            # Add handlers
            self.application.add_handler(CommandHandler("start", self.start_command))
            self.application.add_handler(CommandHandler("clone", self.clone_command))
            self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
            
            # Start the bot (run_polling handles its own event loop)
            logger.info("Starting YouTube Downloader Bot...")
            self.application.run_polling(drop_pending_updates=True)
            
        except Exception as e:
            logger.error(f"Error in bot startup: {e}")
            raise
    
    async def stop(self):
        """Stop the bot gracefully"""
        if self.application:
            await self.application.stop()
            await self.application.shutdown()
    
    async def start_command(self, update: Update, context: CallbackContext):
        """Handle /start command"""
        if not update.message:
            return
            
        welcome_message = (
            "🎵 សូមស្វាគមន៍មកកាន់ YouTube Music Bot\n\n"
            "📋 របៀបប្រើ:\n"
            "• ផ្ញើ YouTube URL ដើម្បីទាញយកចម្រៀង\n"
            "• /clone - បង្កើត bot ផ្ទាល់ខ្លួនរបស់អ្នក\n\n"
            "🎧 គុណភាព: 320kbps MP3\n"
            "⚡ គ្មានដែនកំណត់ទំហំ ឬរយៈពេល"
        )
        await update.message.reply_text(welcome_message, reply_to_message_id=update.message.message_id)
    
    async def clone_command(self, update: Update, context: CallbackContext):
        """Handle /clone command to create new bot instance with different token"""
        if not update.message or not update.effective_user:
            return
            
        user_id = update.effective_user.id
        
        if not context.args:
            await update.message.reply_text(
                "📋 របៀបប្រើ: /clone <BOT_TOKEN>\n\n"
                "🔐 ដាក់ bot token របស់អ្នកដើម្បីបង្កើត bot instance ថ្មី\n"
                "⚠️ Token នេះនឹងត្រូវបានរក្សាទុកសម្រាប់ bot របស់អ្នកតែប៉ុណ្ណោះ",
                reply_to_message_id=update.message.message_id
            )
            return
        
        new_token = context.args[0].strip()
        
        # Validate token format (basic check)
        if not self.validate_token(new_token):
            await update.message.reply_text(
                "❌ Bot token មិនត្រឹមត្រូវ\n\n"
                "📝 Token ត្រូវមានទម្រង់: 123456789:ABCDEFGHIJKLMNOP-qrstuvwxyz\n"
                "🤖 សូមទទួលបាន token ពី @BotFather",
                reply_to_message_id=update.message.message_id
            )
            return
        
        try:
            # Test the token by creating a temporary bot instance
            test_application = Application.builder().token(new_token).build()
            await test_application.initialize()
            test_bot_info = await test_application.bot.get_me()
            await test_application.shutdown()
            
            # Store the cloned instance info
            self.cloned_instances[user_id] = {
                'token': new_token,
                'bot_username': test_bot_info.username,
                'bot_name': test_bot_info.first_name,
                'created_at': datetime.now()
            }
            
            await update.message.reply_text(
                f"✅ ជោគជ័យ! Bot របស់អ្នកត្រូវបានបង្កើត\n\n"
                f"🤖 ឈ្មោះ Bot: {test_bot_info.first_name}\n"
                f"📎 Username: @{test_bot_info.username}\n\n"
                f"🎵 ឥឡូវអ្នកអាចប្រើ @{test_bot_info.username} ដើម្បីទាញយកចម្រៀង!\n"
                f"📋 កម្មវិធីនេះដំណើរការដូចគ្នាទៅនឹង bot មេ",
                reply_to_message_id=update.message.message_id
            )
            
            # Start the cloned bot instance
            await self.start_cloned_bot(new_token, user_id)
            
        except Exception as e:
            logger.error(f"Error creating cloned bot for user {user_id}: {e}")
            await update.message.reply_text(
                "❌ មិនអាចបង្កើត bot បាន\n\n"
                "🔍 សូមពិនិត្យ:\n"
                "• Bot token ត្រឹមត្រូវ\n" 
                "• Bot មិនទាន់ត្រូវបានប្រើនៅកន្លែងផ្សេង\n"
                "• Bot មានសិទ្ធិគ្រប់គ្រាន់",
                reply_to_message_id=update.message.message_id
            )
    
    def validate_token(self, token: str) -> bool:
        """Validate bot token format"""
        import re
        # Basic token format: numbers:letters/symbols
        pattern = r'^\d+:[A-Za-z0-9_-]+$'
        return bool(re.match(pattern, token)) and len(token.split(':')) == 2
    
    async def start_cloned_bot(self, token: str, owner_id: int):
        """Start a cloned bot instance in a separate task"""
        def run_cloned_bot():
            try:
                cloned_bot = YouTubeDownloaderBot(token)
                cloned_bot.start()  # This method already handles its own event loop
            except Exception as e:
                logger.error(f"Error running cloned bot for user {owner_id}: {e}")
        
        # Start cloned bot as a background task
        import threading
        thread = threading.Thread(target=run_cloned_bot, daemon=True)
        thread.start()
    
    async def handle_message(self, update: Update, context: CallbackContext):
        """Handle incoming messages"""
        # Check if message and text exist
        if not update.message or not update.message.text or not update.effective_user:
            return
            
        user_id = update.effective_user.id
        message_text = update.message.text.strip()
        
        # Check if message contains a YouTube URL
        if not is_youtube_url(message_text):
            await update.message.reply_text("❌ សូមផ្ញើ YouTube URL ត្រឹមត្រូវ។", reply_to_message_id=update.message.message_id)
            return
        
        # Process the YouTube URL as a background task
        asyncio.create_task(self.process_youtube_url(update, message_text))
    
    def check_rate_limit(self, user_id: int) -> bool:
        """Check if user is within rate limits"""
        current_time = datetime.now()
        
        if user_id not in self.user_requests:
            self.user_requests[user_id] = []
        
        # Remove old requests outside the time window
        self.user_requests[user_id] = [
            req_time for req_time in self.user_requests[user_id]
            if current_time - req_time < timedelta(seconds=RATE_LIMIT_WINDOW)
        ]
        
        # Check if user has exceeded the limit
        if len(self.user_requests[user_id]) >= RATE_LIMIT_MAX_REQUESTS:
            return False
        
        # Add current request
        self.user_requests[user_id].append(current_time)
        return True
    
    async def process_youtube_url(self, update: Update, url: str):
        """Process YouTube URL and download video"""
        if not update.message or not update.effective_user or not update.effective_chat:
            return
            
        user_id = update.effective_user.id
        file_path = None  # Initialize to prevent unbound variable issues
        
        # Send initial processing message
        processing_msg = await update.message.reply_text("🔄 កំពុងដំណើរការ...", reply_to_message_id=update.message.message_id)
        
        try:
            # Show typing indicator
            await update.effective_chat.send_action(ChatAction.TYPING)
            
            # Get video info first
            logger.info(f"Getting video info for user {user_id}: {url}")
            video_info = await self.downloader.get_video_info(url)
            
            if not video_info:
                await processing_msg.edit_text("❌ មិនអាចទាញយកព័ត៌មានវីដេអូបាន។ សូមពិនិត្យ URL ។")
                return
            
            title = video_info.get('title', 'Unknown Title')
            duration = video_info.get('duration', 0)
            uploader = video_info.get('uploader', 'Unknown')
            
            # Show upload audio action
            await update.effective_chat.send_action(ChatAction.UPLOAD_DOCUMENT)
            
            # Download the video
            logger.info(f"Starting download for user {user_id}: {title}")
            file_path = await self.downloader.download_video(url)
            
            if not file_path or not os.path.exists(file_path):
                await processing_msg.edit_text("❌ ទាញយកមិនបានជោគជ័យ។ វីដេអូអាចនឹងមិនមាន ឬត្រូវបានរឹតបន្តឹង។")
                return
            
            # Check file size
            file_size = os.path.getsize(file_path)
            if file_size > MAX_FILE_SIZE:
                os.remove(file_path)  # Clean up
                await processing_msg.edit_text(
                    f"❌ ឯកសារធំពេក ({format_file_size(file_size)})។ "
                    f"កម្រិត Telegram គឺ {format_file_size(MAX_FILE_SIZE)}។"
                )
                return
            
            # Send the audio file with retry mechanism
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    with open(file_path, 'rb') as audio_file:
                        filename = sanitize_filename(f"{title}.mp3")
                        await update.message.reply_audio(
                            audio=audio_file,
                            filename=filename,
                            title=title,
                            performer=uploader,
                            caption="@limsovannrady_DownloaderBot",
                            reply_to_message_id=update.message.message_id,
                            read_timeout=120  # 2 minutes timeout
                        )
                    break  # Success, exit retry loop
                except Exception as upload_error:
                    if attempt < max_retries - 1:
                        logger.warning(f"Upload attempt {attempt + 1} failed: {upload_error}. Retrying...")
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    else:
                        raise upload_error  # Re-raise on final attempt
            
            # Delete processing message and clean up file
            await processing_msg.delete()
            if os.path.exists(file_path):
                os.remove(file_path)
            
            logger.info(f"Successfully sent audio to user {user_id}: {title}")
            
        except Exception as e:
            logger.error(f"Error processing video for user {user_id}: {e}")
            try:
                await processing_msg.edit_text(
                    "❌ មានបញ្ហាកើតឡើងក្នុងការដំណើរការសំណើរបស់អ្នក។ "
                    "សូមព្យាយាមម្តងទៀតនៅពេលក្រោយ ឬពិនិត្យមើលថាតើវីដេអូអាចចូលដំណើរការបានដែរឬទេ។"
                )
            except:
                pass  # Message might have been deleted already
            
            # Clean up any temporary files
            try:
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as cleanup_error:
                logger.error(f"Error cleaning up file: {cleanup_error}")