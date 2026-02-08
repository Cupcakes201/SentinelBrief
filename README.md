# SentinelBrief

**SentinelBrief** is a lightweight, local-first intelligence aggregator tailored for security professionals. It fetches news from RSS feeds, filters them by time to avoid duplicates, and provides real-time alerts for critical keywords via a modern web interface.

## 🚀 Quick Start

### 1. Automated Setup
Run the setup script for your operating system to install Python dependencies and initialize the database.

**Windows:**
```cmd
setup_win.bat
```

**SentinelBrief** is a professional-grade, cross-platform Intelligence Gathering Service designed for SOC analysts and security researchers. It aggregates RSS feeds, identifies critical security threats using keyword matching, and presents them in a high-performance, aesthetically pleasing dashboard.

## 🚀 Key Features

*   **Automated Intelligence**: Polls multiple sources (CISA, ThreatPost, etc.) to fetch the latest security news.
*   **Targeted Detection**:
    *   **Security Alerts**: Highlights critical keywords (e.g., "Ransomware", "Zero-day") with aggressive red alerting.
    *   **Interest Filters**: Separates general interests (e.g., "AI", "Python") from noise.
*   **Visual Themes**:
    *   🟣 **Default**: Clean Slate/Cyan professional look.
    *   🟢 **Matrix**: High-contrast, hacker-style green on black.
    *   🔮 **Cyberpunk**: Neon purple, pink, and yellow aesthetic.
    *   🟠 **Ubuntu**: Classic Aubergine and Orange theme.
*   **Professional 4-Tab Interface**:
    *   🏠 **Home**: consolidated feed of all intelligence + "Full System Scan".
    *   🛡️ **Security**: Dedicated Red/Critical alert stream + "Critical Scan".
    *   ✨ **Interests**: Curated feed based on your interests + "Interest Scan".
    *   ⚙️ **Settings**: Complete system control (Ports, Config, Keywords, Logs).
*   **Remote Management**:
    *   **Port Configuration**: Change the dashboard port (default: 8000) directly from the UI.
    *   **Bulk Import**: Upload `.txt` wordlists to instantly populate Security or Interest keywords.
    *   **Service Control**: Restart or Purge the system via the dashboard.
*   **Local-First Privacy**: All data is stored locally in SQLite. Zero telemetry.

## 🛠️ Quick Start

### Prerequisites
*   Python 3.10+
*   Windows / Linux / macOS

### Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/sentinel-brief.git
    cd sentinel-brief
    ```

2.  **Setup Environment**:
    *   **Windows**: Run `setup_win.bat`
    *   **Linux/Mac**: Run `./setup_linux.sh`

### Usage

1.  **Start the Service (Background Ingestion)**:
    ```bash
    python main.py start
    ```

2.  **Launch the Dashboard (UI)**:
    ```bash
    python main.py serve
    ```
    Access the dashboard at: [http://127.0.0.1:8000](http://127.0.0.1:8000)

## 🧠 Intelligence Logic

SentinelBrief categorizes news into three tiers:

1.  **Security (Critical)**: Matches keywords in your "Security Keywords" list.
    *   *Action*: Marked as CRITICAL, red alerts, separate tab.
2.  **Interest**: Matches keywords in your "Interest Filters" list (and NOT in Security).
    *   *Action*: Added to "Interests" tab (Purple/Orange accent).
3.  **General**: Everything else.
    *   *Action*: Stored in database but kept out of main tabs to reduce noise (unless Full Scan is viewed).

## 🏗️ System Architecture

SentinelBrief follows a decoupled micro-service architecture:

+----------------+       +-------------------+       +------------------+
|   Dashboard    | <---> |  SQLite Database  | <---> |   Feed Engine    |
| (FastAPI + JS) |       | (sentinel.db)     |       | (Async Poll Loop)|
+----------------+       +-------------------+       +------------------+
        ^                         ^                           |
        |                         |                           |
User Interactions        Configuration & Signal          RSS Feeds
(Theme, Restart)         (Keywords, Intervals)           (Internet)

1.  **Dashboard**: A FastAPI backend serving a static HTML/JS frontend. It reads/writes to the DB but does NOT fetch feeds directly (unless a manual scan is triggered).
2.  **Feed Engine**: A separate async loop that polls RSS feeds based on the `polling_interval`. It checks `metadata` table for "restart" signals from the dashboard.
3.  **Database**: The central source of truth. Stores parsed news, configuration settings, and inter-process signals.

## ⚠️ Operation & Maintenance

*   **Manual Scans**: Use the "Settings" tab to trigger targeted scans.
    *   `Critical`: Checks only for alert keywords (Fast).
    *   `Interests`: Updates your interest feed.
    *   `Full`: Ingests everything.
*   **Purge**: The "Purge All Data" button wipes the database and resets the sync timestamp. Use with caution.
*   **Configuration**: Polling intervals and retention policies are applied immediately upon saving.

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on how to submit intelligence feeds and refine keywords. Please submit a PR or open an issue for feature requests.

---
*Built for the Modern SOC.*
