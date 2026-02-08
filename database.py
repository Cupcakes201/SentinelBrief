import sqlite3
import logging
from datetime import datetime, timedelta
from typing import List, Tuple, Optional
from dataclasses import dataclass
from config import DB_PATH, RETENTION_HOURS

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class NewsItem:
    title: str
    link: str
    published: str
    summary: str
    source: str
    published_parsed: Optional[datetime] = None
    source_rating: str = 'Medium'

class DatabaseManager:
    def __init__(self, db_path: str = str(DB_PATH)):
        self.db_path = db_path
        self._initialize_tables()
        self._check_and_seed_sources()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _initialize_tables(self):
        """Initialize the database schema."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS feeds (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        link TEXT UNIQUE NOT NULL,
                        published TEXT,
                        summary TEXT,
                        source TEXT,
                        category TEXT DEFAULT 'general',
                        fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS metadata (
                        key TEXT PRIMARY KEY,
                        value TEXT
                    )
                ''')
                # Initialize last_sync if not present
                cursor.execute('INSERT OR IGNORE INTO metadata (key, value) VALUES (?, ?)', ('last_sync', datetime.min.isoformat()))
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS critical_keywords (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        keyword TEXT UNIQUE NOT NULL
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS interest_keywords (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        keyword TEXT UNIQUE NOT NULL
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS rss_sources (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        url TEXT UNIQUE NOT NULL,
                        title TEXT,
                        category TEXT DEFAULT 'General',
                        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                conn.commit()

                # Migration: Add columns if they don't exist
                cursor.execute("PRAGMA table_info(feeds)")
                columns = [info[1] for info in cursor.fetchall()]
                if 'source_rating' not in columns:
                    cursor.execute("ALTER TABLE feeds ADD COLUMN source_rating TEXT DEFAULT 'Medium'")
                    logger.info("Migrated 'feeds' table: Added 'source_rating' column.")

                cursor.execute("PRAGMA table_info(rss_sources)")
                columns = [info[1] for info in cursor.fetchall()]
                if 'rating' not in columns:
                    cursor.execute("ALTER TABLE rss_sources ADD COLUMN rating TEXT DEFAULT 'Medium'")
                    logger.info("Migrated 'rss_sources' table: Added 'rating' column.")
                
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Database initialization error: {e}")

    def _check_and_seed_sources(self):
        """Seed existing config sources if DB is empty."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                # Ensure table exists first (it should, but safety first)
                cursor.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='rss_sources'")
                if cursor.fetchone()[0] == 0:
                    return

                cursor.execute("SELECT COUNT(*) FROM rss_sources")
                if cursor.fetchone()[0] == 0:
                    from config import FEED_URLS
                    logger.info("Seeding RSS sources from config...")
                    data = [(url, 'Default Feed') for url in FEED_URLS]
                    cursor.executemany("INSERT OR IGNORE INTO rss_sources (url, title) VALUES (?, ?)", data)
                    conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error seeding sources: {e}")

    def save_entry(self, item: NewsItem, category: str = 'general'):
        """Save a news item to the database."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR IGNORE INTO feeds (title, link, published, summary, source, category, source_rating)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (item.title, item.link, item.published, item.summary, item.source, category, item.source_rating))
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error saving entry: {e}")

    def get_latest(self, limit: int = 50) -> List[Tuple]:
        """Retrieve the latest news items."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT title, link, published, source, category, source_rating FROM feeds
                    ORDER BY fetched_at DESC
                    LIMIT ?
                ''', (limit,))
                return cursor.fetchall()
        except sqlite3.Error as e:
            logger.error(f"Error fetching latest entries: {e}")
            return []

    def get_last_sync(self) -> datetime:
        """Get the last sync timestamp."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT value FROM metadata WHERE key = ?', ('last_sync',))
                result = cursor.fetchone()
                if result:
                    return datetime.fromisoformat(result[0])
                return datetime.min
        except (sqlite3.Error, ValueError) as e:
            logger.error(f"Error getting last sync time: {e}")
            return datetime.min

    def update_last_sync(self, timestamp: datetime):
        """Update the last sync timestamp."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('REPLACE INTO metadata (key, value) VALUES (?, ?)', ('last_sync', timestamp.isoformat()))
                conn.commit()
                # logger.info(f"Updated last_sync to {timestamp.isoformat()}") # Debug
        except sqlite3.Error as e:
            logger.error(f"Error updating last sync time: {e}")

    def prune_old(self, hours: int = 24):
        """Remove items older than X hours."""
        try:
            cutoff = datetime.now() - timedelta(hours=hours)
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM feeds WHERE published < ?', (cutoff.isoformat(),))
                deleted = cursor.rowcount
                conn.commit()
                if deleted > 0:
                    logger.info(f"Pruned {deleted} old items (Retention: {hours}h).")
        except sqlite3.Error as e:
            logger.error(f"Error pruning old items: {e}")

    def purge_all(self):
        """
        Stop the world, clear everything.
        Clears all tables and resets last_sync_timestamp.
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM feeds')
                # Reset last_sync to current time as per requirement: "Reset the last_sync_timestamp to the current moment."
                # This implies we ignore old news and start fresh from now.
                now = datetime.now().isoformat()
                cursor.execute('REPLACE INTO metadata (key, value) VALUES (?, ?)', ('last_sync', now))
                conn.commit()
                logger.info("Manual database purge executed by user.")
        except sqlite3.Error as e:
            logger.error(f"Error purging database: {e}")

    # --- Keyword Management ---

    def add_keyword(self, keyword: str):
        """Add a critical keyword."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('INSERT OR IGNORE INTO critical_keywords (keyword) VALUES (?)', (keyword.strip(),))
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error adding keyword: {e}")

    def remove_keyword(self, keyword_id: int):
        """Remove a critical keyword by ID."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM critical_keywords WHERE id = ?', (keyword_id,))
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error removing keyword: {e}")

    def get_keywords(self) -> List[Tuple[int, str]]:
        """Get all critical keywords."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT id, keyword FROM critical_keywords ORDER BY keyword')
                return cursor.fetchall()
        except sqlite3.Error as e:
            logger.error(f"Error fetching keywords: {e}")
            return []

    def add_interest_keyword(self, keyword: str):
        """Add an interest keyword."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('INSERT OR IGNORE INTO interest_keywords (keyword) VALUES (?)', (keyword.strip(),))
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error adding interest keyword: {e}")

    def remove_interest_keyword(self, keyword_id: int):
        """Remove an interest keyword by ID."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM interest_keywords WHERE id = ?', (keyword_id,))
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error removing interest keyword: {e}")

    def get_interest_keywords(self) -> List[Tuple[int, str]]:
        """Get all interest keywords."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT id, keyword FROM interest_keywords ORDER BY keyword')
                return cursor.fetchall()
        except sqlite3.Error as e:
            logger.error(f"Error fetching interest keywords: {e}")
            return []

    def bulk_add_keywords(self, keywords: List[str], category: str) -> int:
        """Bulk add keywords to the specified category table."""
        table = 'critical_keywords' if category == 'critical' else 'interest_keywords'
        count = 0
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                # Prepare list of tuples
                data = [(k,) for k in keywords]
                cursor.executemany(f'INSERT OR IGNORE INTO {table} (keyword) VALUES (?)', data)
                count = cursor.rowcount
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Bulk add error: {e}")
        return count

    # --- RSS Source Management ---

    def get_sources(self) -> List[Tuple[int, str, str]]:
        """Get all RSS sources."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT id, url, title, rating FROM rss_sources ORDER BY url')
                return cursor.fetchall()
        except sqlite3.Error as e:
            logger.error(f"Error fetching sources: {e}")
            return []

    def get_active_feed_sources(self) -> List[str]:
        """Get list of source names that already have at least one item."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT DISTINCT source FROM feeds')
                return [row[0] for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error fetching active sources: {e}")
            return []

    def add_source(self, url: str, rating: str = 'Medium') -> bool:
        """Add a new RSS source. Raises sqlite3.IntegrityError if duplicate."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('INSERT INTO rss_sources (url, title, rating) VALUES (?, ?, ?)', (url.strip(), 'User Added', rating))
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            raise
        except sqlite3.Error as e:
            logger.error(f"Error adding source: {e}")
            return False

    def remove_source(self, source_id: int):
        """Remove an RSS source by ID."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM rss_sources WHERE id = ?', (source_id,))
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error removing source: {e}")

    def bulk_add_rss_sources(self, urls: List[str]) -> int:
        """Bulk add RSS sources."""
        count = 0
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                data = [(url.strip(), 'User Imported') for url in urls if url.strip()]
                cursor.executemany('INSERT OR IGNORE INTO rss_sources (url, title) VALUES (?, ?)', data)
                count = cursor.rowcount
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error bulk adding sources: {e}")
        return count

    # --- Configuration Methods ---

    def get_config(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get a configuration value."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT value FROM metadata WHERE key = ?', (key,))
                res = cursor.fetchone()
                return res[0] if res else default
        except sqlite3.Error as e:
            logger.error(f"Error getting config {key}: {e}")
            return default

    def set_config(self, key: str, value: str):
        """Set a configuration value."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('REPLACE INTO metadata (key, value) VALUES (?, ?)', (key, str(value)))
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error setting config {key}: {e}")
