from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
from html import escape
import json
from pathlib import Path
import re
import sys

from src.fetch_feeds import clean_text, fetch_feeds_with_status, load_config, safe_url
from src.filter_digest import OTHER_CATEGORY, filter_with_config, matching_keywords, parse_published
from src.market_data import IST, build_market_cards, fetch_markets

WEB_DIR = Path(__file__).resolve().parent / "web"
DATA_PATTERN = re.compile(r'<script type="application/json" id="pulse-data">(.*?)</script>', re.S)

# Extra subjects counted in the "In the headlines" panel, with their aliases.
TOPICS = {
    "RBI": ["rbi", "reserve bank"],
    "Rupee": ["rupee"],
    "Nifty": ["nifty"],
    "Sensex": ["sensex"],
    "IPOs": ["ipo", "ipos"],
    "SEBI": ["sebi"],
    "Inflation": ["inflation", "cpi"],
    "Bonds": ["bond", "bonds", "yield", "yields", "treasury"],
    "Gold": ["gold"],
    "Crude oil": ["oil", "crude"],
    "Banks": ["bank", "banks", "banking"],
    "Dividends": ["dividend", "dividends"],
    "Railways": ["railway", "railways", "rail", "train", "trains"],
    "Highways": ["highway", "highways", "nhai", "expressway"],
    "Real estate": ["real estate", "housing", "realty", "rera"],
    "US Fed": ["fed", "federal reserve"],
    "AI": ["ai", "artificial intelligence"],
    "Chips": ["chip", "chips", "semiconductor", "semiconductors", "chipmakers"],
    "Nvidia": ["nvidia"],
    "China": ["china", "chinese"],
    "Tariffs": ["tariff", "tariffs"],
    "Earnings": ["earnings", "profit", "results"],
}


def clean_feed_text(value: str) -> str:
    """Decode HTML entities that some RSS feeds include in headline text."""
    return clean_text(value)


def load_previous(html_path: str = "docs/index.html") -> dict:
    """Read the data embedded in the last generated dashboard."""
    try:
        match = DATA_PATTERN.search(Path(html_path).read_text(encoding="utf-8"))
        data = json.loads(match.group(1)) if match else {}
        if not isinstance(data, dict):
            return {}
        for market in data.get("markets") or []:
            for key in ("daily", "intraday"):
                if key in market:
                    market[key] = _unpack(market[key])
        return data
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def _pack(series: list) -> dict:
    """Store a price series compactly: first time, gaps in minutes, rounded prices."""
    if not series:
        return {}
    gaps = [round((b[0] - a[0]) / 60) for a, b in zip(series, series[1:])]
    values = [round(v) if v >= 10000 else round(v, 1) if v >= 1000 else round(v, 2) for _, v in series]
    return {"t": series[0][0], "g": gaps, "v": values}


def _unpack(packed) -> list:
    if not isinstance(packed, dict) or not packed.get("v"):
        return []
    stamp, series = packed["t"], []
    for gap, value in zip([0, *packed["g"]], packed["v"]):
        stamp += gap * 60
        series.append([stamp, value])
    return series


def _compact_market(market: dict) -> dict:
    out = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in market.items()}
    for key in ("daily", "intraday"):
        if key in out:
            out[key] = _pack(out[key])
    return out


def _embed_json(data: dict) -> str:
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def _story(article: dict, categories: dict) -> dict:
    title = clean_feed_text(article.get("title") or "Untitled")
    link = safe_url(article.get("link") or "")
    category = article.get("category") or OTHER_CATEGORY
    published = parse_published(article.get("published") or "")
    return {
        "id": hashlib.sha1((link or title).encode("utf-8")).hexdigest()[:12],
        "title": title,
        "link": link,
        "source": article.get("source") or "News source",
        "category": category,
        "summary": clean_feed_text(article.get("summary") or ""),
        "time": int(published.timestamp()) if published else None,
        "tags": _tags(title, categories.get(category)),
    }


def _tags(title: str, keywords) -> list[str]:
    tags: list[str] = []
    for keyword in sorted(matching_keywords(title, keywords), key=len, reverse=True):
        if not any(keyword in tag for tag in tags):
            tags.append(keyword)
    return tags[:3]


def _when(story: dict) -> str:
    if not story["time"]:
        return ""
    return datetime.fromtimestamp(story["time"], IST).strftime("%d %b %Y, %H:%M IST")


def trending_topics(stories: list[dict], limit: int = 10) -> list[dict]:
    topics = []
    for label, aliases in TOPICS.items():
        count = sum(1 for story in stories if matching_keywords(story["title"], aliases))
        if count >= 2:
            topics.append({"label": label, "count": count, "terms": aliases})
    topics.sort(key=lambda topic: (-topic["count"], topic["label"]))
    return topics[:limit]


def _markdown(stories, ordered, label, total, markets) -> str:
    lines = ["# Market Pulse", "", f"_Last updated: {label} · Total stories: {total}_", ""]
    quotes = [m for m in markets or [] if m.get("available") and m.get("group") == "india"]
    if quotes:
        lines += ["| Index | Level | Change | As of |", "| --- | ---: | ---: | --- |"]
        for m in quotes:
            change = f"{m['change']:+.2f}%" if m.get("change") is not None else "n/a"
            lines.append(f"| {m['name']} | {m['price']:,.2f} | {change} | {m['updated']} |")
        lines.append("")

    grouped = defaultdict(list)
    for story in stories:
        grouped[story["category"]].append(story)
    for category in ordered:
        if not grouped.get(category):
            continue
        lines += [f"## {category}", ""]
        for story in grouped[category]:
            title = story["title"].replace("[", r"\[").replace("]", r"\]")
            link = story["link"].replace("(", "%28").replace(")", "%29").replace(" ", "%20")
            meta = " · ".join(v for v in (story["source"], _when(story)) if v)
            lines.append(f"- [{title}]({link}) — _{meta}_")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def _static_story(story: dict) -> str:
    title = escape(story["title"])
    if story["link"]:
        title = f'<a class="story-title" href="{escape(story["link"], quote=True)}" target="_blank" rel="noopener noreferrer">{title}</a>'
    else:
        title = f'<span class="story-title">{title}</span>'
    return (
        f'<article class="story" data-category="{escape(story["category"], quote=True)}">'
        f'<div class="story-meta"><span class="story-source">{escape(story["source"])}</span>'
        f'<span>{escape(_when(story))}</span></div>{title}</article>'
    )


def _render(template: str, values: dict) -> str:
    # Single pass, so placeholder-like text inside a headline is never expanded.
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], template)


def generate_outputs(
    articles: list[dict],
    categories: dict[str, list[str]],
    digest_path: str = "DIGEST.md",
    html_path: str = "docs/index.html",
    markets: list[dict] | None = None,
    sources: list[dict] | None = None,
    now: datetime | None = None,
) -> None:
    now_utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    updated_label = now_utc.strftime("%d %B %Y · %H:%M UTC")
    market_cards_html = build_market_cards() if markets is None else build_market_cards(markets)

    stories = [_story(article, categories) for article in articles]
    present = Counter(story["category"] for story in stories)
    ordered = [str(c) for c in categories if present[str(c)]]
    ordered += [c for c in present if c not in ordered]

    Path(digest_path).write_text(_markdown(stories, ordered, updated_label, len(stories), markets), encoding="utf-8")

    if sources is None:
        sources = [{"name": name, "ok": True} for name in dict.fromkeys(s["source"] for s in stories)]
    shown = Counter(story["source"] for story in stories)
    data = {
        "generated": int(now_utc.timestamp()),
        "categories": ordered,
        "stories": stories,
        "markets": [_compact_market(m) for m in markets or []],
        "sources": [{**source, "shown": shown[source["name"]]} for source in sources],
        "topics": trending_topics(stories),
    }

    static = "\n".join(_static_story(s) for s in stories[:40]) or (
        '<p class="empty">No stories were found in this update. Check the RSS feeds in config.yaml and rebuild.</p>'
    )
    page = _render(
        (WEB_DIR / "template.html").read_text(encoding="utf-8"),
        {
            "css": (WEB_DIR / "styles.css").read_text(encoding="utf-8"),
            "js": (WEB_DIR / "app.js").read_text(encoding="utf-8"),
            "data": _embed_json(data),
            "cards": market_cards_html,
            "stories": static,
            "count": str(len(stories)),
            "updated": escape(now_utc.astimezone(IST).strftime("%d %b %Y, %H:%M IST")),
            "date": escape(now_utc.astimezone(IST).strftime("%A, %d %B %Y")),
        },
    )
    html_path_obj = Path(html_path)
    html_path_obj.parent.mkdir(parents=True, exist_ok=True)
    html_path_obj.write_text(page, encoding="utf-8")


def merge_previous(raw: list[dict], statuses: list[dict], previous: dict) -> list[dict]:
    """Carry over the last stories of any feed that failed in this run."""
    failed = {status["name"]: status for status in statuses if not status["ok"]}
    merged = list(raw)
    for story in previous.get("stories") or []:
        status = failed.get(story.get("source"))
        if status:
            status["stale"] = True
            item = {k: story.get(k, "") for k in ("title", "link", "source", "summary")}
            item["published"] = datetime.fromtimestamp(story["time"], timezone.utc).isoformat() if story.get("time") else ""
            merged.append(item)
    return merged


def main(config_path: str = "config.yaml", digest_path: str = "DIGEST.md", html_path: str = "docs/index.html") -> int:
    config = load_config(config_path)
    if not config.get("feeds"):
        print(f"Error: no feeds found in {config_path}. Run this from the repository root.")
        return 1

    previous = load_previous(html_path)
    raw, statuses = fetch_feeds_with_status(config_path)
    if not raw:
        print("Error: no feed returned stories. The existing digest and dashboard were left unchanged.")
        return 1

    articles = filter_with_config(merge_previous(raw, statuses, previous), config)
    markets = fetch_markets(previous.get("markets"))
    generate_outputs(articles, config.get("categories") or {}, digest_path, html_path, markets=markets, sources=statuses)
    fresh = sum(1 for m in markets if m["available"] and not m.get("stale"))
    print(f"Generated digest with {len(articles)} articles and {fresh} of {len(markets)} market quotes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
