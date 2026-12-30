# Market Pulse Digest

An India-first markets dashboard with index charts, sector moves, global prices and financial headlines, built by Python and published on GitHub Pages.

This project gathers publicly available headlines and market quotes for reading convenience. It is not investment advice.

**Live dashboard:** [https://ishaanryu.github.io/market-pulse-digest/](https://ishaanryu.github.io/market-pulse-digest/)  
**Latest Markdown digest:** [`DIGEST.md`](./DIGEST.md)

![Market Pulse dashboard showing the Nifty 50 summary, index cards, a price chart and the latest headlines](docs/screenshots/dashboard.png)

## Features

- **Market overview:** NIFTY 50, SENSEX, BANK NIFTY and INDIA VIX with intraday sparklines and a short summary of the session.
- **Interactive charts:** Ranges from one day to one year, with previous close, returns, and day and 52-week ranges.
- **Sector heatmap:** Twelve NSE sector and broader-market indices, ranked over the period you choose.
- **Global markets:** World indices, the US 10-year yield, USD/INR, gold, silver, Brent crude and Bitcoin.
- **News reader:** Summaries, search, filters for category, source, time and topic, sorting, three layouts, saved stories, read tracking and CSV export.
- **Everyday details:** Light and dark themes, shareable filter links, keyboard shortcuts (press `?`) and a mobile layout.

## How it works

1. **Fetch feeds** (`src/fetch_feeds.py`): Downloads the RSS or Atom feeds in `config.yaml` in parallel, with a 10-second timeout each. If a feed fails, the build prints a warning and reuses that feed's stories from the previous dashboard.
2. **Filter and group** (`src/filter_digest.py`): Removes duplicates, old stories and excluded headlines, assigns each story to a category, and sorts newest first. Headlines that match nothing go to **Other Market News**.
3. **Fetch quotes** (`src/market_data.py`): Requests prices and one year of history for 28 markets from Yahoo Finance's public chart endpoint. A failed quote falls back to its last known value, or is shown as unavailable.
4. **Render** (`src/build_site.py`): Writes [`DIGEST.md`](./DIGEST.md) and a single self-contained [`docs/index.html`](./docs/index.html) from the template, styles and script in `src/web/`. GitHub Pages publishes the `docs/` folder from `main`.
5. **Automate** (`.github/workflows/daily_digest.yml`): A GitHub Actions workflow runs the tests, rebuilds the digest on weekdays, and commits `DIGEST.md` and `docs/index.html` when those files change.

If no feed returns any stories, the build stops with an error and leaves the existing files unchanged.

## Run locally

You need Python 3.11 or newer and network access. GitHub Actions runs the tests on Python 3.11 and 3.12.

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.build_site
```

On Windows, activate the environment with `.venv\Scripts\activate` instead of `source .venv/bin/activate`.

The build writes `DIGEST.md` and `docs/index.html`. Open `docs/index.html` in a browser to view the dashboard locally. To change the design, edit the files in `src/web/` and rebuild.

## Run the tests

After installing dependencies:

```bash
python -m pytest
```

The tests run offline, using sample data in place of live feeds and quotes:

- `tests/test_fetch_feeds.py`: RSS parsing, malformed XML, a failing feed, and the structure of `config.yaml`.
- `tests/test_filter.py`: Duplicate removal, keyword matching, sorting, and the uncategorized fallback.
- `tests/test_market_data.py`: Price changes, India time conversion, and unavailable quotes.
- `tests/test_build_site.py`: Markdown and HTML output, and escaping of headline text.
- `tests/test_dashboard.py`: Summaries, Atom feeds, per-feed rules, price history, and recovery from outages.

GitHub Actions also runs these tests on every pull request.

## Change feeds and keywords

Edit [`config.yaml`](./config.yaml).

- Under `feeds`, each entry needs a `name` and an RSS or Atom `url`.
- Under `categories`, each category name maps to a list of keywords.

Keyword matching ignores case and matches whole words, so `ai` matches “AI chips” but not “said”. The first matching category in the file wins.

Each feed also accepts these optional settings:

| Setting | Effect |
| --- | --- |
| `category` | Puts every story from the feed in this category. |
| `fallback_category` | Category for stories that match no keyword. |
| `match_categories` | Limits matching to the listed categories. |
| `keyword_overrides` | Replaces a category's keywords for this feed. |
| `max_items` | Keeps only this many of the newest stories. |

Under `settings`, `max_age_days` drops older stories and `exclude_titles` drops headlines that contain any listed phrase. After editing, run `python -m src.build_site` to rebuild. The tracked markets are listed in `src/market_data.py`.

Current feeds: Economic Times Markets, Economic Times Infra, LiveMint Markets, LiveMint Industry, CNBC Economy, and Yahoo Finance via Google News.

Current categories: Indian Markets & Macro, Indian Infrastructure & Capex, Global Markets & AI, and Business & Industry.

## Automation schedule

GitHub Actions cron times are in UTC. India Standard Time is UTC+5:30.

The **Build Market Pulse Digest** workflow (`.github/workflows/daily_digest.yml`) runs Monday to Friday:

| Configured schedule | UTC | India time |
| --- | --- | --- |
| `0 2 * * 1-5` | 02:00 | 07:30 |
| `*/15 3-10 * * 1-5` | Every 15 minutes, 03:00–10:45 | Every 15 minutes, 08:30–16:15 |

Every run starts with `python -m pytest`, and a failing test stops the build. Only one build runs at a time. You can also start a build manually from the Actions tab. GitHub may start scheduled jobs later than the cron time or skip some of them.

## Project structure

```text
.github/workflows/daily_digest.yml   Scheduled build; runs tests, then rebuilds
.github/workflows/tests.yml          Tests for pull requests and pushes to main
src/fetch_feeds.py                   RSS and Atom fetcher and parser
src/filter_digest.py                 Deduplication and keyword grouping
src/market_data.py                   Yahoo Finance quotes and price history
src/build_site.py                    Markdown and HTML generator
src/web/                             Dashboard template, styles and script
tests/                               Pytest unit tests
docs/index.html                      GitHub Pages dashboard
docs/screenshots/dashboard.png       Dashboard screenshot used in this README
DIGEST.md                            Auto-updated Markdown digest
config.yaml                          RSS feeds and category keywords
requirements.txt                     PyYAML and pytest
```

## Limitations

- The dashboard shows headlines, summaries and prices for information only. It is not investment advice.
- Prices are a snapshot taken at build time. They do not update while the page is open.
- Quotes come from an unofficial Yahoo Finance endpoint and may be delayed or unavailable.
- The trading-hours indicator uses regular NSE hours and does not know about exchange holidays.
- Grouping depends on headline keywords and feed settings, so some stories land in the wrong category.
- Saved stories and read history stay in one browser on one device.
- Scheduled GitHub Actions runs can start late, so the dashboard timestamp may be later than the configured cron time.
- The unit tests use sample data, so they do not detect changes in a live feed or in Yahoo Finance’s response format.

## License

This project is released under the [MIT License](LICENSE).
