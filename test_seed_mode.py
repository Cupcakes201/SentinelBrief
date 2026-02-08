import asyncio
import unittest
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta
from engine import FeedEngine, NewsItem

class TestSeedMode(unittest.TestCase):
    def setUp(self):
        self.mock_db = MagicMock()
        self.engine = FeedEngine(self.mock_db)
        # Prevent actual sleep
        self.engine._is_relevant = MagicMock(return_value=(True, 'general'))
        self.engine._send_notification = MagicMock()

    def create_mock_entry(self, title, link, published_dt, summary):
        entry = MagicMock()
        entry.title = title
        entry.link = link
        entry.published_parsed = published_dt.timetuple() if published_dt else None
        entry.summary = summary
        # Support .get() method used in engine.py
        def get_side_effect(key, default=None):
            return getattr(entry, key, default)
        entry.get.side_effect = get_side_effect
        return entry

    @patch('engine.feedparser.parse')
    def test_seed_mode_new_source(self, mock_parse):
        # Setup: DB has no active sources
        self.mock_db.get_active_feed_sources.return_value = [] 
        self.mock_db.get_sources.return_value = [(1, 'http://test.com/rss', 'Test Feed')]
        self.mock_db.get_keywords.return_value = []
        self.mock_db.get_interest_keywords.return_value = []
        
        now = datetime.now()
        self.mock_db.get_last_sync.return_value = now
        self.mock_db._get_connection.return_value.__enter__.return_value.execute.return_value.fetchone.return_value = [1] 

        entry1 = self.create_mock_entry("Latest Item", "http://test.com/1", now - timedelta(hours=1), "Summary 1")
        entry2 = self.create_mock_entry("Older Item", "http://test.com/2", now - timedelta(hours=5), "Summary 2")
        
        mock_feed = MagicMock()
        mock_feed.entries = [entry1, entry2]
        # properly mock feed.feed.get('title')
        mock_feed.feed = MagicMock()
        mock_feed.feed.get.return_value = "New Source"
        
        mock_parse.return_value = mock_feed
        
        # Execution
        asyncio.run(self.engine.poll_feeds(scan_type='all'))

        # Verification
        saved_titles = [call.args[0].title for call in self.mock_db.save_entry.call_args_list]
        print(f"Saved Titles: {saved_titles}")
        
        self.assertIn("Latest Item", saved_titles, "Latest item should be saved in Seed Mode")

    @patch('engine.feedparser.parse')
    def test_no_seed_mode_existing_source(self, mock_parse):
        # Setup: Source IS active
        self.mock_db.get_active_feed_sources.return_value = ["Existing Source"]
        self.mock_db.get_sources.return_value = [(1, 'http://test.com/rss', 'Existing Source')]
        self.mock_db.get_keywords.return_value = []
        self.mock_db.get_interest_keywords.return_value = []
        
        now = datetime.now()
        self.mock_db.get_last_sync.return_value = now

        entry1 = self.create_mock_entry("Old Item", "http://test.com/1", now - timedelta(hours=1), "")
        
        mock_feed = MagicMock()
        mock_feed.entries = [entry1]
        mock_feed.feed = MagicMock()
        mock_feed.feed.get.return_value = "Existing Source"
        
        mock_parse.return_value = mock_feed

        # Execution
        asyncio.run(self.engine.poll_feeds(scan_type='all'))

        # Verification
        saved_titles = [call.args[0].title for call in self.mock_db.save_entry.call_args_list]
        print(f"Saved Titles (Existing): {saved_titles}")
        self.assertNotIn("Old Item", saved_titles)

if __name__ == '__main__':
    unittest.main()
