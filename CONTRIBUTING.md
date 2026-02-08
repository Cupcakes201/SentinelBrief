# Contributing to SentinelBrief

SentinelBrief thrives on shared intelligence. The threat landscape moves fast, and no single analyst can track every source. By contributing high-fidelity RSS feeds, refined keywords, or code improvements, you help the entire community stay ahead of emerging threats.

## 1. Submitting Threat Intelligence

To "train" the dashboard, we rely on a curated list of high-signal RSS feeds. If you know of a reliable source (CISA, a specific research blog, a CERT feed), please submit it using the template below.

### RSS Feed Suggestion Template

Please open an Issue or a Pull Request adding your source to `config.py` (or suggesting it here), following this format:

| Field | Description | Example |
| :--- | :--- | :--- |
| **Source Name** | The display name of the publisher. | `CISA Alerts` |
| **URL** | The direct XML/RSS link. | `https://www.cisa.gov/cybersecurity-advisories/all.xml` |
| **Reliability Tier** | **High** (Gov/CERT), **Medium** (News), **Low** (Blog). | `High` |
| **Justification** | Why is this source valuable? | *Official US government advisories on exploited vulnerabilities.* |

**Note:** We prioritize sources that provide full-text content or clear summaries over those that just link to paywalled articles.

## 2. Keyword Refinement Logic

SentinelBrief uses a two-tier relevance engine. When suggesting new keywords, please categorize them correctly to avoid "alert fatigue."

### 🔴 Critical (Security Tab)
*   **Purpose:** Immediate attention required. "Page the analyst."
*   **Criteria:** Active exploitation, critical vulnerabilities, ransomware campaigns, major breaches.
*   **Examples:** `Ransomware`, `Zero-day`, `CVSS:10`, `Remote Code Execution`, `Active Exploitation`.
*   **Effect:** items appear in the **Security** tab with red highlighting and trigger system notifications.

### ✨ Interest (Interests Tab)
*   **Purpose:** Situational awareness and professional development.
*   **Criteria:** broad topics, tools, languages, or sectors you care about but aren't immediate emergencies.
*   **Examples:** `Python`, `Machine Learning`, `Docker`, `Rust`, `Kubernetes`.
*   **Effect:** Items appear in the **Interests** tab (Purple/Orange accent) for casual review.

## 3. Code Submission Guidelines

We welcome improvements to the engine and dashboard!

1.  **Fork the Repository**: Create your own branch for the feature/fix.
2.  **Configuration Changes**:
    *   If updating `config.py`, ensure specific local paths are **removed** or strictly generic (use relative paths `Path(__file__).parent`).
    *   Do not commit personal API keys or internal IP addresses.
3.  **Logic Logic**:
    *   `engine.py`: Core logic for fetching and parsing.
    *   `database.py`: Schema and storage.
    *   If you change the database schema, please include a dedicated migration function or clear instructions on how to upgrade.
4.  **Sanitization**:
    *   **CRITICAL**: specific search history, local file paths (e.g., `C:/Users/Name/...`), and internal IPs must be scrubbed before pushing.
    *   Run a `grep` or text search for "Users", "192.168", or "10." to catch accidental leaks.

## 4. Pull Request Process

1.  Open a PR describing your change.
2.  Link to the relevant issue (if any).
3.  Wait for a maintainer review.
4.  Once merged, your intelligence will be part of the default SentinelBrief distribution!

---
*Thank you for helping us build a smarter, faster open-source intelligence tool.*
