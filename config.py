import os
from pathlib import Path

# Base Directory
BASE_DIR = Path(__file__).resolve().parent

# Database Configuration
DB_NAME = "sentinel_brief.db"
DB_PATH = BASE_DIR / DB_NAME

# Feed Configuration
FEED_URLS = [
    "https://feeds.bbci.co.uk/news/rss.xml",
    "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",
    "https://www.theguardian.com/world/rss",
    "http://feeds.arstechnica.com/arstechnica/index",
    "https://www.cisa.gov/cybersecurity-advisories/all.xml",
    "https://feeds.feedburner.com/TheHackersNews",
    "https://www.bleepingcomputer.com/feed/",
    "https://isc.sans.edu/rssfeed.xml",
    "https://krebsonsecurity.com/feed/",
    "https://www.darkreading.com/rss.xml",
    "https://feeds.feedburner.com/TheHackersNews",           # Seguridad tradicional
    "https://hnrss.org/frontpage?points=100",               # Lo mejor de la comunidad tech
    "https://www.cisa.gov/cybersecurity-advisories/all.xml" # Alertas de CISA
]

# Retention Policy
RETENTION_HOURS = 24  # Keep data only for the last 24 hours
POLLING_INTERVAL = 600  # Poll every 10 minutes (600 seconds)

# Logging
LOG_FILE = BASE_DIR / "sentinel_brief.log"
