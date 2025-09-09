#!/usr/bin/env python3
"""
Telegram YouTube Downloader Bot
Main entry point for the application
"""

import asyncio
import logging
import os
import pytz
from bot import YouTubeDownloaderBot

# Set timezone to avoid APScheduler issues
os.environ.setdefault('TZ', 'UTC')

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    """Main function to start the bot"""
    try:
        # Get bot token from environment variables
        bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not bot_token:
            logger.error("TELEGRAM_BOT_TOKEN environment variable is required")
            return
        
        # Create and start the bot (run_polling handles the event loop)
        bot = YouTubeDownloaderBot(bot_token)
        bot.start()
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")

if __name__ == '__main__':
    main()