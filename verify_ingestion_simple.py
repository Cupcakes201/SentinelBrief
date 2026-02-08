import sys
from unittest.mock import MagicMock

# Mock dependencies BEFORE importing engine
mock_feedparser = MagicMock()
sys.modules['feedparser'] = mock_feedparser
sys.modules['plyer'] = MagicMock()

# Setup Mock Feed Data
from datetime import datetime, timedelta

class MockEntry:
    def __init__(self, title, published_parsed):
        self.title = title
        self.published_parsed = published_parsed
        self.link = "http://example.com"
        self.summary = "summary"
        self.source = "Test Source"
    
    def get(self, key, default=None):
        return getattr(self, key, default)

class MockFeed:
    def __init__(self, entries):
        self.entries = entries
        self.feed = {'title': 'Test Source'}

def mock_parse(url):
    # Old item
    old_date = (datetime.now() - timedelta(days=2)).timetuple()
    # New item
    new_date = (datetime.now() - timedelta(minutes=5)).timetuple()
    
    items = [
        MockEntry("Old Item", old_date),
        MockEntry("New Item", new_date)
    ]
    return MockFeed(items)

mock_feedparser.parse = mock_parse

# Now import engine
import asyncio
import os
import sqlite3
from engine import FeedEngine
from database import DatabaseManager

async def test_engine():
    db_path = "test_verify.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    print(f"Creating test DB at {db_path}")
    db = DatabaseManager(db_path)
    
    # 1. Setup Source
    db.add_source("http://test.com/rss")
    
    # 2. Check Seed Mode (DB is empty)
    engine = FeedEngine(db)
    print("Running Poll 1 (Seed Mode)...")
    await engine.poll_feeds()
    
    # Verify: Should have 1 item (The newest one)
    items = db.get_latest()
    print(f"Items in DB: {len(items)}")
    for i in items:
        print(f" - {i[0]} ({i[2]})")

    if len(items) == 1 and "New Item" in items[0][0]:
        print("PASS: Seed Mode ingested Single Newest Item.")
    else:
        print("FAIL: Seed Mode did not ingest exactly one newest item. Found: " + str(len(items)))
        
    last_sync_1 = db.get_last_sync()
    print(f"Last Sync after Poll 1: {last_sync_1}")
    
    # 3. Running Poll 2 (Simulate updated sync)
    print("Running Poll 2 (Normal Mode)...")
    await asyncio.sleep(1)
    await engine.poll_feeds()
    
    items_2 = db.get_latest()
    print(f"Items in DB after Poll 2: {len(items_2)}")
    if len(items_2) == 1:
        print("PASS: Normal Mode did not ingest duplicates/old items.")
    else:
        print("FAIL: Normal Mode ingested items.")

    last_sync_2 = db.get_last_sync()
    print(f"Last Sync after Poll 2: {last_sync_2}")
    
    if last_sync_2 > last_sync_1:
         print("PASS: last_sync updated.")
    else:
         print("FAIL: last_sync did not update.")

    # Cleanup
    # os.remove(db_path)

if __name__ == "__main__":
    asyncio.run(test_engine())
