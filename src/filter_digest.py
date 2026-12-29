from collections import Counter
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from functools import lru_cache
import re
from src.fetch_feeds import clean_text, collapse, fetch_all_feeds, load_config, safe_url

OTHER_CATEGORY = "Other Market News"


def normalize_title(title: str) -> str:
    cleaned = re.sub(r"[^\w\s]|_+", " ", clean_text(title).lower())
    return re.sub(r"\s+", " ", cleaned).strip()


@lru_cache(maxsize=2048)
def _keyword_pattern(keyword: str) -> re.Pattern:
    # Whole-word match that also works for keywords such as "s&p 500" or "c++".
    start = r"(?<!\w)" if re.match(r"\w", keyword) else ""
    end = r"(?!\w)" if re.search(r"\w$", keyword) else ""
    body = r"[\s-]+".join(re.escape(part) for part in keyword.split())
    return re.compile(start + body + end)


def matching_keywords(title: str, keywords) -> list[str]:
    lower_title = title.lower()
    found = []
    for kw in keywords or []:
        kw_clean = str(kw).strip().lower()
        if kw_clean and _keyword_pattern(kw_clean).search(lower_title):
            found.append(kw_clean)
    return found


def categorize_title(title: str, categories: dict[str, list[str]], fallback: str = OTHER_CATEGORY) -> str:
    for category, keywords in categories.items():
        if matching_keywords(title, keywords):
            return category
    return fallback


def parse_published(published: str) -> datetime | None:
    if not published:
        return None
    published = published.strip()
    try:
        dt = parsedate_to_datetime(published)
    except (TypeError, ValueError, IndexError):
        try:
            dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_sort_key(published: str) -> float:
    dt = parse_published(published)
    return dt.timestamp() if dt else 0.0


def _categorize_for_feed(title: str, categories: dict, rule: dict) -> str:
    fixed = rule.get("category")
    if fixed:
        return str(fixed)
    candidates = categories
    allowed = rule.get("match_categories")
    overrides = rule.get("keyword_overrides") or {}
    if allowed is not None or overrides:
        names = [str(name) for name in allowed] if allowed is not None else list(categories)
        candidates = {name: overrides.get(name, categories.get(name, [])) for name in names}
    return categorize_title(title, candidates, str(rule.get("fallback_category") or OTHER_CATEGORY))


def filter_articles(
    articles: list[dict],
    categories: dict[str, list[str]],
    feed_rules: dict[str, dict] | None = None,
    exclude_titles: list[str] | None = None,
    max_age_days: float | None = None,
    now: datetime | None = None,
) -> list[dict]:
    if not articles:
        return []

    feed_rules = feed_rules or {}
    excluded = [str(term).lower() for term in exclude_titles or [] if str(term).strip()]
    cutoff = None
    if max_age_days:
        cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=float(max_age_days))

    seen_titles: set[str] = set()
    seen_links: set[str] = set()
    filtered: list[dict] = []

    for item in articles:
        title = collapse(clean_text(item.get("title") or ""))
        link = safe_url(item.get("link") or "")
        if not title or not link or _is_excluded(item, excluded, cutoff):
            continue

        norm_title = normalize_title(title) or title.lower()
        if norm_title in seen_titles or link in seen_links:
            continue
        seen_titles.add(norm_title)
        seen_links.add(link)

        rule = feed_rules.get(item.get("source", ""), {})
        enriched = dict(item)
        enriched["title"] = title
        enriched["link"] = link
        enriched["category"] = _categorize_for_feed(title, categories, rule)
        filtered.append(enriched)

    filtered.sort(key=lambda x: _parse_sort_key(x.get("published", "")), reverse=True)

    # Keep only the newest stories from feeds that set max_items.
    per_source: Counter = Counter()
    limited = []
    for item in filtered:
        source = item.get("source", "")
        limit = feed_rules.get(source, {}).get("max_items")
        per_source[source] += 1
        if limit and per_source[source] > int(limit):
            continue
        limited.append(item)
    return limited


def _is_excluded(item: dict, excluded: list[str], cutoff: datetime | None) -> bool:
    title = clean_text(item.get("title") or "").lower()
    if any(term in title for term in excluded):
        return True
    if cutoff:
        published = parse_published(item.get("published", ""))
        if published and published < cutoff:
            return True
    return False


def filter_with_config(articles: list[dict], config: dict, now: datetime | None = None) -> list[dict]:
    categories = config.get("categories") or {}
    settings = config.get("settings") or {}
    rules = {str(feed.get("name")): feed for feed in config.get("feeds") or [] if isinstance(feed, dict)}
    return filter_articles(
        articles,
        categories,
        feed_rules=rules,
        exclude_titles=settings.get("exclude_titles"),
        max_age_days=settings.get("max_age_days"),
        now=now,
    )


def build_filtered_digest(config_path: str = "config.yaml") -> tuple[list[dict], dict[str, list[str]]]:
    config = load_config(config_path)
    categories = config.get("categories", {}) or {}
    raw_articles = fetch_all_feeds(config_path=config_path)
    return filter_with_config(raw_articles, config), categories
