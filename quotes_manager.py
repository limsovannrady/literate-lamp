"""
Quote management system for the YouTube Downloader Bot
Handles storing, retrieving, and managing video quotes
"""

import logging
import psycopg2
from typing import List, Dict, Optional
import os

logger = logging.getLogger(__name__)

class QuotesManager:
    def __init__(self):
        self.db_url = os.getenv('DATABASE_URL')
        
    def get_connection(self):
        """Get database connection"""
        return psycopg2.connect(self.db_url)
    
    def add_quote(self, user_id: int, video_url: str, video_title: str, quote_text: str, 
                  video_timestamp: int = 0, uploader: str = None, video_id: str = None) -> bool:
        """Add a new quote to the database"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO quotes (user_id, video_url, video_title, quote_text, 
                                          video_timestamp, uploader, video_id)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """, (user_id, video_url, video_title, quote_text, video_timestamp, uploader, video_id))
                    conn.commit()
                    return True
        except Exception as e:
            logger.error(f"Error adding quote: {e}")
            return False
    
    def get_user_quotes(self, user_id: int, limit: int = 10) -> List[Dict]:
        """Get quotes for a specific user"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT id, video_title, quote_text, video_timestamp, uploader, created_at
                        FROM quotes 
                        WHERE user_id = %s 
                        ORDER BY created_at DESC 
                        LIMIT %s
                    """, (user_id, limit))
                    
                    columns = ['id', 'video_title', 'quote_text', 'video_timestamp', 'uploader', 'created_at']
                    return [dict(zip(columns, row)) for row in cur.fetchall()]
        except Exception as e:
            logger.error(f"Error getting user quotes: {e}")
            return []
    
    def get_random_quote(self) -> Optional[Dict]:
        """Get a random quote from the database"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT video_title, quote_text, uploader, video_timestamp
                        FROM quotes 
                        ORDER BY RANDOM() 
                        LIMIT 1
                    """)
                    row = cur.fetchone()
                    if row:
                        return {
                            'video_title': row[0],
                            'quote_text': row[1],
                            'uploader': row[2],
                            'video_timestamp': row[3]
                        }
        except Exception as e:
            logger.error(f"Error getting random quote: {e}")
            return None
    
    def search_quotes(self, search_term: str, limit: int = 5) -> List[Dict]:
        """Search quotes by text content"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT video_title, quote_text, uploader, video_timestamp
                        FROM quotes 
                        WHERE quote_text ILIKE %s OR video_title ILIKE %s
                        ORDER BY created_at DESC 
                        LIMIT %s
                    """, (f'%{search_term}%', f'%{search_term}%', limit))
                    
                    columns = ['video_title', 'quote_text', 'uploader', 'video_timestamp']
                    return [dict(zip(columns, row)) for row in cur.fetchall()]
        except Exception as e:
            logger.error(f"Error searching quotes: {e}")
            return []
    
    def delete_quote(self, quote_id: int, user_id: int) -> bool:
        """Delete a quote (only by the user who created it)"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        DELETE FROM quotes 
                        WHERE id = %s AND user_id = %s
                    """, (quote_id, user_id))
                    conn.commit()
                    return cur.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting quote: {e}")
            return False
    
    def get_quote_stats(self, user_id: int) -> Dict:
        """Get quote statistics for a user"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        SELECT COUNT(*) as total_quotes,
                               COUNT(DISTINCT video_id) as unique_videos
                        FROM quotes 
                        WHERE user_id = %s
                    """, (user_id,))
                    row = cur.fetchone()
                    return {
                        'total_quotes': row[0] if row else 0,
                        'unique_videos': row[1] if row else 0
                    }
        except Exception as e:
            logger.error(f"Error getting quote stats: {e}")
            return {'total_quotes': 0, 'unique_videos': 0}