from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import yaml


def load_config(config_path: str = "config.yaml") -> dict:
    path = Path(config_path)
    if not path.exists():
        return {"feeds": [], "categories": {}}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {"feeds": [], "categories": {}}


def _text(element: ET.Element | None, tag: str) -> str:
    if element is None:
        return ""
    child = element.find(tag)
    if child is not None and child.text:
        return child.text.strip()
    return ""


def parse_rss_xml(xml_bytes: bytes, source_name: str) -> list[dict]:
    articles: list[dict] = []
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return articles

    for item in root.findall(".//item"):
        title = _text(item, "title")
        link = _text(item, "link")
        published = _text(item, "pubDate")
        if title and link:
            articles.append(
                {
                    "title": title,
                    "link": link,
                    "published": published,
                    "source": source_name,
                }
            )
    return articles


def fetch_all_feeds(config_path: str = "config.yaml", timeout: int = 10) -> list[dict]:
    config = load_config(config_path)
    all_articles: list[dict] = []
    headers = {"User-Agent": "Mozilla/5.0 (compatible; MarketPulseDigest/1.0)"}

    for feed in config.get("feeds", []):
        name = feed.get("name", "Unknown Source")
        url = feed.get("url", "")
        if not url:
            continue
        try:
            req = Request(url, headers=headers)
            with urlopen(req, timeout=timeout) as response:
                raw_data = response.read()
            all_articles.extend(parse_rss_xml(raw_data, name))
        except (URLError, TimeoutError, ValueError, OSError) as exc:
            print(f"Warning: failed to fetch {name} ({url}): {exc}")

    return all_articles


if __name__ == "__main__":
    items = fetch_all_feeds()
    print(f"Fetched {len(items)} articles.")
