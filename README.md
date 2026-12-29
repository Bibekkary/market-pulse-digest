# Market Pulse Digest

Collects headlines from public financial RSS feeds and publishes a Markdown digest plus a static GitHub Pages dashboard.

This project gathers publicly available headlines and market quotes for reading convenience. It is not investment advice.

**Live dashboard:** [https://bibekkary.github.io/market-pulse-digest/](https://bibekkary.github.io/market-pulse-digest/)  
**Latest Markdown digest:** [`DIGEST.md`](./DIGEST.md)

![Market Pulse dashboard showing Indian index quotes, a global markets strip, and a searchable news feed](docs/screenshots/dashboard.png)

## How it works

1. **Fetch feeds** (`src/fetch_feeds.py`): Reads the RSS URLs in `config.yaml` with Python’s standard library. Each request times out after 10 seconds. If a feed fails, the script prints a warning and continues with the remaining feeds.
2. **Fetch quotes** (`src/market_data.py`): Requests NIFTY 50, SENSEX, BANK NIFTY, and INDIA VIX quotes from Yahoo Finance’s public chart endpoint. Missing quotes are shown as unavailable.
3. **Filter and group** (`src/filter_digest.py`): Drops items that lack a title or link, removes duplicate headlines, assigns each story to the first matching category in `config.yaml`, and sorts newest first. Headlines that match no keyword go to **Other Market News**.
4. **Render** (`src/build_site.py`): Writes [`DIGEST.md`](./DIGEST.md) and [`docs/index.html`](./docs/index.html). GitHub Pages publishes the `docs/` folder from `main`.
5. **Automate** (`.github/workflows/daily_digest.yml`): A GitHub Actions workflow runs the tests, rebuilds the digest on weekdays, and commits `DIGEST.md` and `docs/index.html` when those files change.

The dashboard includes search, category filters, and sorting. Headline links open the original publisher pages.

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

The build writes `DIGEST.md` and `docs/index.html`. Open `docs/index.html` in a browser to view the dashboard locally.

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

GitHub Actions also runs these tests on every pull request.

## Change feeds and keywords

Edit [`config.yaml`](./config.yaml).

- Under `feeds`, each entry needs a `name` and an RSS `url`.
- Under `categories`, each category name maps to a list of keywords.

Keyword matching is case-insensitive and uses whole words. For example, `ai` matches “AI chips” and does not match “said”. The first matching category in the file wins. After editing the file, run `python -m src.build_site` to rebuild the digest.

Current feeds:

- Economic Times Markets
- Economic Times Infra
- LiveMint Markets
- LiveMint Industry
- CNBC Economy
- Yahoo Finance via Google News

Current categories: Indian Markets & Macro, Indian Infrastructure & Capex, and Global Markets & AI.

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
src/fetch_feeds.py                   RSS fetcher and parser
src/filter_digest.py                 Deduplication and keyword grouping
src/market_data.py                   Yahoo Finance quote cards
src/build_site.py                    Markdown and HTML generator
tests/                               Pytest unit tests
docs/index.html                      GitHub Pages dashboard
docs/screenshots/dashboard.png       Dashboard screenshot used in this README
DIGEST.md                            Auto-updated Markdown digest
config.yaml                          RSS feeds and category keywords
requirements.txt                     PyYAML and pytest
```

## Limitations

- The digest lists headlines and links from public RSS feeds. It does not provide analysis, recommendations, or investment advice.
- A feed that is down, blocked, or no longer published is skipped. The rest of the digest still builds.
- Only RSS `<item>` entries with both a title and a link are kept. Atom feeds are not parsed.
- Grouping depends on headline keywords. A story can land in **Other Market News** even when it is relevant, and a short keyword can pull in unrelated headlines.
- Categories with no matching stories are omitted from the digest and dashboard.
- Index quotes come from Yahoo Finance and may be delayed or unavailable. The global markets strip lists names only; it does not show live quotes for those markets.
- Scheduled GitHub Actions runs can start late, so the dashboard timestamp may be later than the configured cron time.
- The unit tests use sample data, so they do not detect changes in a live feed or in Yahoo Finance’s response format.
