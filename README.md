# Market Pulse Digest

Automated market and macro news digest powered by Python and GitHub Actions. Fetches public financial RSS feeds with zero API keys, deduplicates headlines, groups stories by sector, and publishes a daily Markdown report and static GitHub Pages dashboard every weekday.

**Live Dashboard:** [https://bibekkary.github.io/market-pulse-digest/](https://bibekkary.github.io/market-pulse-digest/)  
**Latest Markdown Digest:** [`DIGEST.md`](./DIGEST.md)

## How It Works
1. **Fetch (`src/fetch_feeds.py`):** Pulls public financial and economic RSS feeds listed in `config.yaml` using Python's standard library (`urllib.request` and `xml.etree.ElementTree`) with graceful timeout and error handling.
2. **Filter & Categorize (`src/filter_digest.py`):** Normalizes headlines, removes cross-feed duplicates, matches stories against tracked sector keywords (`Macro & Rates`, `Infrastructure & Capex`, `Tech & AI`), and sorts newest first.
3. **Render (`src/build_site.py`):** Generates both `DIGEST.md` and a responsive, zero-dependency static webpage (`docs/index.html`) hosted via GitHub Pages.
4. **Automate (`.github/workflows/daily_digest.yml`):** Runs `pytest` and rebuilds the digest automatically every weekday via GitHub Actions, committing updates only when new stories appear.

## Project Structure
```text
├── .github/workflows/daily_digest.yml  # Scheduled weekday CI/CD workflow
├── src/
│   ├── fetch_feeds.py                  # RSS XML fetcher & parser
│   ├── filter_digest.py                # Deduplication & keyword tagging
│   └── build_site.py                   # Markdown & HTML static site generator
├── tests/test_filter.py                # Pytest unit tests
├── docs/index.html                     # Live GitHub Pages dashboard
├── DIGEST.md                           # Auto-updated Markdown digest
└── config.yaml                         # RSS feeds & sector keywords
