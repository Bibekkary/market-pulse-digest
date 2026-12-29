from concurrent.futures import ThreadPoolExecutor
from html import unescape
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
import re
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import yaml

ATOM = "{http://www.w3.org/2005/Atom}"
DC = "{http://purl.org/dc/elements/1.1/}"
MAX_FEED_BYTES = 5_000_000
MAX_SUMMARY_CHARS = 280
USER_AGENT = "Mozilla/5.0 (compatible; MarketPulseDigest/1.0)"


def load_config(config_path: str = "config.yaml") -> dict:
    path = Path(config_path)
    if not path.exists():
        return {"feeds": [], "categories": {}}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {"feeds": [], "categories": {}}


def clean_text(value: str) -> str:
    """Decode HTML entities that some feeds encode more than once."""
    text = str(value or "")
    for _ in range(4):
        decoded = unescape(text)
        if decoded == text:
            break
        text = decoded
    return text


def collapse(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def safe_url(value: str) -> str:
    """Return the URL only when it is an absolute http(s) link."""
    url = (value or "").strip()
    try:
        parsed = urlparse(url)
    except ValueError:
        return ""
    if parsed.scheme.lower() in ("http", "https") and parsed.netloc:
        return url
    return ""


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        self.parts.append(" ")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def make_summary(raw: str, title: str) -> str:
    if not raw:
        return ""
    text = raw
    for _ in range(2):
        extractor = _TextExtractor()
        extractor.feed(text)
        extractor.close()
        text = collapse(clean_text("".join(extractor.parts)))
        if not re.search(r"</?[a-zA-Z][^>]*>", text):
            break
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    # Some feeds repeat the headline as the description.
    if not text or text.lower().startswith(title.lower()):
        return ""
    if len(text) > MAX_SUMMARY_CHARS:
        text = text[:MAX_SUMMARY_CHARS].rsplit(" ", 1)[0].rstrip(" ,;:-–—") + "…"
    return text


def _text(element: ET.Element | None, tag: str) -> str:
    if element is None:
        return ""
    child = element.find(tag)
    if child is not None and child.text:
        return child.text.strip()
    return ""


def _article(title: str, link: str, published: str, source: str, description: str) -> dict | None:
    title = collapse(clean_text(title))
    link = safe_url(link)
    if not title or not link:
        return None
    article = {"title": title, "link": link, "published": published, "source": source}
    summary = make_summary(description, title)
    if summary:
        article["summary"] = summary
    return article


def _parse_root(root: ET.Element, source_name: str) -> list[dict]:
    articles: list[dict] = []

    # RSS 2.0 uses <item>; RSS 1.0 puts <item> in its own namespace.
    items = [el for el in root.iter() if el.tag == "item" or el.tag.endswith("}item")]
    for item in items:
        ns = item.tag[: -len("item")]
        title = _text(item, ns + "title")
        publisher = _text(item, ns + "source")
        if publisher and title.endswith(" - " + publisher):
            title = title[: -len(" - " + publisher)]
        published = _text(item, ns + "pubDate") or _text(item, DC + "date")
        article = _article(title, _text(item, ns + "link"), published, source_name, _text(item, ns + "description"))
        if article:
            articles.append(article)

    for entry in root.iter(ATOM + "entry"):
        link = ""
        for candidate in entry.findall(ATOM + "link"):
            if candidate.get("rel", "alternate") == "alternate" and candidate.get("href"):
                link = candidate.get("href")
                break
        published = _text(entry, ATOM + "published") or _text(entry, ATOM + "updated")
        description = _text(entry, ATOM + "summary") or _text(entry, ATOM + "content")
        article = _article(_text(entry, ATOM + "title"), link, published, source_name, description)
        if article:
            articles.append(article)
    return articles


def parse_rss_xml(xml_bytes: bytes, source_name: str) -> list[dict]:
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []
    return _parse_root(root, source_name)


def _fetch_one(feed: dict, timeout: int) -> tuple[list[dict], dict]:
    name = str(feed.get("name") or "Unknown Source")
    url = str(feed.get("url") or "")
    status = {"name": name, "ok": False, "count": 0, "error": ""}
    try:
        if not safe_url(url):
            raise ValueError("feed URL must start with http:// or https://")
        req = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=timeout) as response:
            raw_data = response.read()
        if len(raw_data) > MAX_FEED_BYTES:
            raise ValueError("feed is too large")
        try:
            root = ET.fromstring(raw_data)
        except ET.ParseError as exc:
            raise ValueError(f"response is not valid XML ({exc})") from exc
        articles = _parse_root(root, name)
        if not articles:
            raise ValueError("feed contained no stories")
    except (URLError, TimeoutError, ValueError, OSError, HTTPException) as exc:
        print(f"Warning: failed to fetch {name} ({url}): {exc}")
        status["error"] = str(exc)[:160]
        return [], status
    status.update(ok=True, count=len(articles))
    return articles, status


def fetch_feeds_with_status(config_path: str = "config.yaml", timeout: int = 10) -> tuple[list[dict], list[dict]]:
    config = load_config(config_path)
    feeds = [feed for feed in (config.get("feeds") or []) if isinstance(feed, dict) and feed.get("url")]
    if not feeds:
        return [], []
    with ThreadPoolExecutor(max_workers=min(8, len(feeds))) as pool:
        results = list(pool.map(lambda feed: _fetch_one(feed, timeout), feeds))
    articles = [article for batch, _ in results for article in batch]
    return articles, [status for _, status in results]


def fetch_all_feeds(config_path: str = "config.yaml", timeout: int = 10) -> list[dict]:
    return fetch_feeds_with_status(config_path, timeout)[0]


if __name__ == "__main__":
    items = fetch_all_feeds()
    print(f"Fetched {len(items)} articles.")
