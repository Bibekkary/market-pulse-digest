import io
from pathlib import Path
from urllib.error import URLError

from src import fetch_feeds
from src.fetch_feeds import fetch_all_feeds, load_config, parse_rss_xml

RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel>
  <item>
    <title>  Nifty closes higher  </title>
    <link>https://example.com/nifty</link>
    <pubDate>Tue, 29 Dec 2026 10:00:00 GMT</pubDate>
  </item>
  <item><title>Story without a link</title></item>
</channel></rss>"""


def test_parses_complete_items_and_skips_incomplete_ones():
    assert parse_rss_xml(RSS, "Feed A") == [
        {
            "title": "Nifty closes higher",
            "link": "https://example.com/nifty",
            "published": "Tue, 29 Dec 2026 10:00:00 GMT",
            "source": "Feed A",
        }
    ]


def test_malformed_xml_returns_no_articles():
    assert parse_rss_xml(b"<rss><channel>", "Feed A") == []


def test_one_failing_feed_does_not_stop_the_others(tmp_path, monkeypatch):
    config = tmp_path / "config.yaml"
    config.write_text(
        "feeds:\n"
        "  - {name: Broken, url: 'https://broken.example/rss'}\n"
        "  - {name: Working, url: 'https://working.example/rss'}\n",
        encoding="utf-8",
    )

    def fake_urlopen(request, timeout):
        if "broken" in request.full_url:
            raise URLError("unreachable")
        return io.BytesIO(RSS)

    monkeypatch.setattr(fetch_feeds, "urlopen", fake_urlopen)
    articles = fetch_all_feeds(str(config))
    assert [article["source"] for article in articles] == ["Working"]


def test_missing_config_returns_empty_defaults(tmp_path):
    assert load_config(str(tmp_path / "missing.yaml")) == {"feeds": [], "categories": {}}


def test_repository_config_is_valid():
    config = load_config(str(Path(__file__).resolve().parents[1] / "config.yaml"))
    assert config["feeds"]
    for feed in config["feeds"]:
        assert feed.get("name")
        assert str(feed.get("url", "")).startswith(("http://", "https://"))
    assert config["categories"]
    for keywords in config["categories"].values():
        assert isinstance(keywords, list) and keywords
