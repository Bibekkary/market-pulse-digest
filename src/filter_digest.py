from email.utils import parsedate_to_datetime
import re
from src.fetch_feeds import fetch_all_feeds, load_config


def normalize_title(title: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]+", " ", title.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def categorize_title(title: str, categories: dict[str, list[str]]) -> str:
    lower_title = title.lower()
    for category, keywords in categories.items():
        for kw in keywords or []:
            kw_clean = str(kw).strip().lower()
            if not kw_clean:
                continue
            if re.search(r"\b" + re.escape(kw_clean) + r"\b", lower_title):
                return category
    return "Other Market News"


def _parse_sort_key(published: str) -> float:
    if not published:
        return 0.0
    try:
        dt = parsedate_to_datetime(published)
        return dt.timestamp()
    except (TypeError, ValueError):
        return 0.0


def filter_articles(articles: list[dict], categories: dict[str, list[str]]) -> list[dict]:
    if not articles:
        return []

    seen_keys: set[str] = set()
    filtered: list[dict] = []

    for item in articles:
        title = (item.get("title") or "").strip()
        link = (item.get("link") or "").strip()
        if not title or not link:
            continue

        norm_title = normalize_title(title)
        dedup_key = f"{link}|{norm_title}"
        if dedup_key in seen_keys or norm_title in seen_keys:
            continue

        seen_keys.add(dedup_key)
        seen_keys.add(norm_title)

        enriched = dict(item)
        enriched["title"] = title
        enriched["link"] = link
        enriched["category"] = categorize_title(title, categories)
        filtered.append(enriched)

    filtered.sort(key=lambda x: _parse_sort_key(x.get("published", "")), reverse=True)
    return filtered


def build_filtered_digest(config_path: str = "config.yaml") -> tuple[list[dict], dict[str, list[str]]]:
    config = load_config(config_path)
    categories = config.get("categories", {}) or {}
    raw_articles = fetch_all_feeds(config_path=config_path)
    return filter_articles(raw_articles, categories), categories
