import asyncio
import logging
from database import DatabaseManager, NewsItem
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TestPurge")

def test_purge():
    logger.info("Starting Purge Verification...")
    db = DatabaseManager()
    
    # 1. Populate DB with dummy data
    logger.info("Populating database with dummy data...")
    dummy_item = NewsItem(
        title="Test News",
        link="http://example.com",
        published=datetime.now().isoformat(),
        summary="Test Summary",
        source="Test Source",
        published_parsed=datetime.now()
    )
    db.save_entry(dummy_item)
    
    # Verify data exists
    items = db.get_latest()
    if not items:
        logger.error("Failed to insert dummy data!")
        return
    logger.info(f"Inserted {len(items)} item(s).")
    
    # 2. Execute Purge
    logger.info("Executing purge...")
    db.purge_all()
    
    # 3. Verify DB is empty
    items_after_purge = db.get_latest()
    if not items_after_purge:
        logger.info("SUCCESS: Database is empty after purge.")
    else:
        logger.error(f"FAILURE: Database still contains {len(items_after_purge)} items!")

    # 4. Verify Last Sync Reset
    last_sync = db.get_last_sync()
    logger.info(f"Last sync reset to: {last_sync}")
    
    # Check if last_sync is recent (within last minute)
    if (datetime.now() - last_sync).total_seconds() < 60:
         logger.info("SUCCESS: Last sync timestamp was reset correctly.")
    else:
         logger.error("FAILURE: Last sync timestamp was NOT reset correctly.")

if __name__ == "__main__":
    try:
        test_purge()
    except Exception as e:
        logger.error(f"An error occurred: {e}")
