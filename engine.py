import asyncio
import feedparser
import logging
from datetime import datetime, timedelta
from time import mktime
from typing import List, Tuple
from config import FEED_URLS, POLLING_INTERVAL, RETENTION_HOURS
from database import DatabaseManager, NewsItem

logger = logging.getLogger(__name__)

class FeedEngine:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.running = False

    def parse_feed(self, url: str) -> List[NewsItem]:
        """Fetch and parse a single feed."""
        try:
            feed = feedparser.parse(url)
            items = []
            for entry in feed.entries:
                # Convert struct_time to datetime
                published_parsed = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    published_parsed = datetime.fromtimestamp(mktime(entry.published_parsed))
                
                # Fallback to current time if parsing fails (though we prefer skipping)
                # But requirement says: "only ingest news where pubDate > last_sync_time"
                # So we MUST have a valid date.
                
                if not published_parsed:
                    continue

                items.append(NewsItem(
                    title=entry.get('title', 'No Title'),
                    link=entry.get('link', ''),
                    published=entry.get('published', str(published_parsed)),
                    summary=entry.get('summary', ''),
                    source=feed.feed.get('title', 'Unknown Source'),
                    published_parsed=published_parsed
                ))
            return items
        except Exception as e:
            logger.error(f"Error parsing feed {url}: {e}")
            return []

    def _check_alerts(self):
        """Check for critical keywords in latest news and notify."""
        from plyer import notification
        
        # Get keywords
        keywords_data = self.db_manager.get_keywords()
        keywords = [k[1].lower() for k in keywords_data]
        
        if not keywords:
            return

        # Get latest items (we could optimize to only get *new* items since last check, 
        # but for now, checking the latest batch is acceptable for this scope)
        items = self.db_manager.get_latest(limit=20)
        
        alerts = []
        for title, link, published, source in items:
            title_lower = title.lower()
            for kw in keywords:
                if kw in title_lower:
                    alerts.append((kw, title))
                    break # One alert per item is enough

        # Deduplication of alerts logic could be added here (e.g., keep track of alerted item IDs)
        # For this minimal implementation, we'll just notify if found in the latest batch.
        # IMPROVEMENT: To avoid spamming on every poll for the same item, we really should track 
        # "alerted" state or only check items with `fetched_at` > `last_poll_time`.
        # Given "Time-Window Filtering: pubDate > last_sync_time" ensures we only ingest NEW items,
        # and we only notify on *ingestion* cycle (inside poll_feeds -> _check_alerts),
        # this logic typically runs on newly ingested items if we passed them to _check_alerts.
        
        # BUT `get_latest` retrieves from DB. We just inserted them.
        # So we should probably pass the *new_items* list to `_check_alerts` to be precise.
        # Let's refactor slightly to pass specific items.
        pass


    def _is_relevant(self, item_title, item_summary, scan_type, crit_keywords, int_keywords) -> Tuple[bool, str]:
        """Determine if item is relevant based on scan type and return (is_relevant, category)."""
        title_low = item_title.lower()
        summary_low = item_summary.lower()
        
        # Check Critical
        for kw in crit_keywords:
            if kw in title_low or kw in summary_low:
                return True, 'security'

        if scan_type == 'critical':
            return False, 'general' # Skip if critical scan and no critical match found above (returned True,'security' if found)

        # Check Interest
        for kw in int_keywords:
            if kw in title_low or kw in summary_low:
                return True, 'interest'

        if scan_type == 'interest':
            return False, 'general' # Skip if interest scan and no interest match

        # 'all' scan accepts everything else as general
        return True, 'general'

    async def poll_feeds(self, scan_type: str = 'all'):
        """
        Polls configured RSS feeds.
        scan_type: 'all', 'critical', 'interest'
        """
        logger.info(f"Starting feed poll... (Mode: {scan_type})")
        
        # Fetch sources from DB
        db_sources = self.db_manager.get_sources()
        if not db_sources:
            logger.warning("No RSS sources configured in database.")
            source_map = {}
        else:
            # Map URL -> Rating
            source_map = {s[1]: s[3] for s in db_sources} # s[1]=url, s[3]=rating

        # Fetch keywords
        crit_keywords_data = self.db_manager.get_keywords()
        crit_keywords = [k[1].lower() for k in crit_keywords_data]
        
        int_keywords_data = self.db_manager.get_interest_keywords()
        int_keywords = [k[1].lower() for k in int_keywords_data]

        last_sync = self.db_manager.get_last_sync()
        new_items_count = 0
        current_sync_time = datetime.now()

        # Check if DB is empty to trigger "Seed Mode"
        is_db_empty = False
        with self.db_manager._get_connection() as conn:
             if conn.execute("SELECT COUNT(*) FROM feeds").fetchone()[0] == 0:
                 is_db_empty = True
                 logger.info("Database is empty. Activating Seed Mode (Single Newest Item per source).")

        # Fetch active sources to determine "New Source" status
        active_sources = set(self.db_manager.get_active_feed_sources())

        for url, rating in source_map.items():
            # logger.info(f"Polling: {url}") # Reduced noise
            items = self.parse_feed(url)
            if not items:
                continue
            
            # Assign Source Rating
            for item in items:
                item.source_rating = rating

            # Identify if we need to seed this source (DB Empty OR New Source)
            source_name = items[0].source
            is_new_source = source_name not in active_sources
            
            # Seed Item Logic: If DB empty or New Source, grab the SINGLE NEWEST item
            seed_item = None
            if (is_db_empty or is_new_source) and items:
                 # Filter items with valid dates
                 valid_items = [i for i in items if i.published_parsed]
                 if valid_items:
                     # Sort DESC by date
                     valid_items.sort(key=lambda x: x.published_parsed, reverse=True)
                     seed_item = valid_items[0]
            
            for item in items:
                # 1. Freshness Check: Is it newer than last_sync?
                is_fresh = item.published_parsed and item.published_parsed > last_sync
                
                # 2. Seed Check: Is it the designated seed item?
                is_seed = (item == seed_item)

                if is_fresh or is_seed:
                    
                    # Determine Category
                    category = 'general' # Default
                    is_relevant, matched_category = self._is_relevant(
                        item.title, item.summary, scan_type, crit_keywords, int_keywords
                    )
                    
                    if is_relevant:
                        category = matched_category
                    elif is_seed:
                        # If it's a seed item but NOT relevant (e.g. no keywords matched),
                        # we still save it as 'general' to ensure feed isn't empty.
                        category = 'general'
                    else:
                        # Not fresh enough, not seed, and not relevant (if filtered scan) -> Skip
                        # (Actually if is_fresh is True, we usually save it. 
                        # But if scan_type='critical' and it's not critical, is_relevant returns False.
                        # So we only save if relevant strict or if it's a seed.)
                        if scan_type != 'all' and not is_relevant:
                             continue
                    
                    # Save to DB
                    self.db_manager.save_entry(item, category)
                    
                    # Trigger Notifications for Security Items
                    if category == 'security':
                            trigger_kw = "Security Alert"
                            for kw in crit_keywords:
                                if kw in item.title.lower() or kw in item.summary.lower():
                                    trigger_kw = kw
                                    break
                            asyncio.create_task(self._send_notification(trigger_kw, item))

                    new_items_count += 1
                    if is_seed:
                        logger.info(f"Seeded source '{source_name}': {item.title}")

        if new_items_count > 0:
            logger.info(f"Poll completed. Ingested {new_items_count} new items.")
        else:
            logger.info("Poll completed. No new items.")

        # Always update sync time if it's a full scan
        if scan_type == 'all':
            self.db_manager.update_last_sync(current_sync_time)

        # Prune old data
        retention_hours = int(self.db_manager.get_config('retention_hours', RETENTION_HOURS))
        self.db_manager.prune_old(hours=retention_hours)

    def check_new_items_for_alerts(self, items: List[NewsItem]):
        """Legacy method, integrated into poll_feeds now."""
        pass

    async def _send_notification(self, keyword, item):
        """Send notification in a separate thread."""
        from plyer import notification
        try:
             # Run blocking notification call in a separate thread
            await asyncio.to_thread(
                notification.notify,
                title=f"ALERT: {str(keyword).upper()}",
                message=f"[{item.source}] {item.title}"[:256],
                app_name="SentinelBrief",
                timeout=10
            )
        except Exception as e:
            logger.error(f"Notification failed: {e}")

    async def run_loop(self):
        """Main execution loop with dynamic config."""
        logger.info("Service started.")
        while True:
            try:
                await self.poll_feeds(scan_type='all')
            except Exception as e:
                logger.error(f"Error in poll loop: {e}")
            
            # Check for restart signal
            cmd = self.db_manager.get_config('service_cmd')
            if cmd == 'restart':
                logger.info("Restart signal received. Reloading configuration...")
                self.db_manager.set_config('service_cmd', 'completed')
                # In a real service, we might re-init `__init__` params here.
                # For now, next poll will pick up new keywords/config automatically.
                # If we needed to reload modules, we'd exit.
                # Let's verify we pick up dynamic config:
                # Polling interval is picked up below. retention is picked up in poll.
                # Keywords are picked up in poll.
                # So essentially, "Restart" here is just logging it and ensuring next poll happens immediately?
                # Or maybe we want to force a poll immediately.
                await self.poll_feeds(scan_type='all')
            
            # Dynamic Polling Interval
            interval_mins = int(self.db_manager.get_config('polling_interval', POLLING_INTERVAL // 60))
            await asyncio.sleep(interval_mins * 60)

    def stop(self):
        """Stop the execution loop."""
        self.running = False
        logger.info("FeedEngine stopping...")
