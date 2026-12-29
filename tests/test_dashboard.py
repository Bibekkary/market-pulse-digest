from datetime import datetime, timezone
import io
import json
from pathlib import Path
from urllib.error import URLError

import pytest

from src import build_site, fetch_feeds, market_data
from src.fetch_feeds import load_config, parse_rss_xml
from src.filter_digest import categorize_title, filter_articles, filter_with_config, parse_published

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]


def item(title, source="A", published="Tue, 29 Dec 2026 10:00:00 GMT", link=None):
    return {"title": title, "source": source, "published": published, "link": link or f"https://example.com/{abs(hash(title))}"}


def test_rss_summary_entities_and_publisher_suffix():
    xml = b"""<rss><channel>
      <item><title>L&amp;amp;T wins   order - Wire</title><source>Wire</source><link>https://e.com/1</link>
        <description>&lt;p&gt;A &lt;b&gt;big&lt;/b&gt; order.&amp;amp;nbsp;&lt;/p&gt;</description></item>
      <item><title>Same text</title><link>https://e.com/2</link><description>Same text  Wire</description></item>
      <item><title>Bad link</title><link>javascript:alert(1)</link></item>
    </channel></rss>"""
    first, second = parse_rss_xml(xml, "Wire")
    assert first["title"] == "L&T wins order"
    assert first["summary"] == "A big order."
    assert "summary" not in second


def test_atom_feed_is_parsed():
    xml = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Atom story</title>
      <link href="https://e.com/a"/><updated>2026-12-29T10:00:00Z</updated></entry></feed>"""
    [story] = parse_rss_xml(xml, "Atom")
    assert story["link"] == "https://e.com/a"
    assert parse_published(story["published"]) == datetime(2026, 12, 29, 10, tzinfo=timezone.utc)


def test_naive_dates_are_treated_as_utc():
    assert parse_published("Tue, 29 Dec 2026 10:00:00 -0000").tzinfo == timezone.utc


def test_keywords_with_symbols_and_hyphens():
    cats = {"G": ["s&p 500", "data center"], "T": ["c++"]}
    assert categorize_title("S&P 500 slips", cats) == "G"
    assert categorize_title("New data-center plan", cats) == "G"
    assert categorize_title("Why C++ matters", cats) == "T"


def test_feed_rules_age_limit_and_exclusions():
    config = {
        "feeds": [
            {"name": "Infra", "category": "Infra"},
            {"name": "World", "fallback_category": "World", "max_items": 2,
             "match_categories": ["India"], "keyword_overrides": {"India": ["india"]}},
        ],
        "categories": {"India": ["india", "inflation"], "Infra": ["port"], "World": ["fed"]},
        "settings": {"max_age_days": 30, "exclude_titles": ["quote page"]},
    }
    result = filter_with_config([
        item("India opens terminal", "Infra"),
        item("Japan inflation rises", "World", "Tue, 29 Dec 2026 11:00:00 GMT"),
        item("India grows", "World"),
        item("Older world story", "World", "Mon, 28 Dec 2026 10:00:00 GMT"),
        item("ACME quote page", "Infra"),
        item("Ancient story", "Infra", "Sat, 30 Nov 2013 14:47:05 GMT"),
    ], config, now=NOW)
    assert [(s["title"], s["category"]) for s in result] == [
        ("Japan inflation rises", "World"), ("India opens terminal", "Infra"), ("India grows", "India")]


def test_same_link_is_a_duplicate():
    assert len(filter_articles([item("One", link="https://e.com/x"), item("Two", link="https://e.com/x")], {})) == 1


def test_config_rules_name_real_categories():
    config = load_config(str(ROOT / "config.yaml"))
    known = set(config["categories"])
    for feed in config["feeds"]:
        used = {feed.get("category"), feed.get("fallback_category"), *feed.get("match_categories", []),
                *feed.get("keyword_overrides", {})} - {None}
        assert used <= known, feed["name"]


def serve(monkeypatch, result):
    body = json.dumps({"chart": {"result": [result]}}).encode()
    monkeypatch.setattr(market_data, "urlopen", lambda request, timeout: io.BytesIO(body))


def test_history_ignores_range_start_and_fills_missing_bar(monkeypatch):
    serve(monkeypatch, {
        "meta": {"regularMarketPrice": 110.0, "chartPreviousClose": 50.0, "regularMarketTime": 10 * 86400 + 3600},
        "timestamp": [8 * 86400, 9 * 86400, 10 * 86400],
        "indicators": {"quote": [{"close": [90.0, 100.0, None]}]},
    })
    data = market_data.get_history("^X")
    assert data["change"] == pytest.approx(10.0)
    assert data["daily"][-1][1] == 110.0


def test_failed_quote_reuses_previous(monkeypatch):
    def fail(request, timeout):
        raise URLError("down")
    monkeypatch.setattr(market_data, "urlopen", fail)
    old = {"symbol": "^NSEI", "name": "NIFTY 50", "group": "india", "available": True, "price": 1.0, "change": 0.5, "updated": "x"}
    markets = market_data.fetch_markets([old])
    assert markets[0]["stale"] and markets[0]["price"] == 1.0
    assert not markets[1]["available"]
    assert "last known" in market_data.build_market_cards(markets)


def test_embedded_data_round_trips_and_is_inert(tmp_path):
    page = tmp_path / "index.html"
    markets = [{"symbol": "^NSEI", "name": "NIFTY 50", "group": "india", "available": True, "price": 100.0,
                "change": 1.0, "updated": "now", "daily": [[0, 99.0], [86400, 100.0]]}]
    title = "</script><script>alert(1)</script> {{css}}"
    build_site.generate_outputs([item(title)], {}, str(tmp_path / "d.md"), str(page), markets=markets, now=NOW)
    html = page.read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in html
    assert "{{css}}" in html
    data = build_site.load_previous(str(page))
    assert data["stories"][0]["title"] == title
    assert data["markets"][0]["daily"] == [[0, 99.0], [86400, 100.0]]
    assert "| NIFTY 50 | 100.00 | +1.00% | now |" in (tmp_path / "d.md").read_text(encoding="utf-8")


def test_build_survives_outages(tmp_path, monkeypatch):
    config = tmp_path / "c.yaml"
    config.write_text("feeds:\n  - {name: One, url: 'https://one.example'}\n  - {name: Two, url: 'https://two.example'}\n")
    paths = (str(config), str(tmp_path / "d.md"), str(tmp_path / "i.html"))
    down = set()

    def fake(request, timeout):
        host = request.host
        if host in down:
            raise URLError("down")
        return io.BytesIO(f"<rss><channel><item><title>{host} story</title><link>https://{host}/1</link></item></channel></rss>".encode())

    monkeypatch.setattr(fetch_feeds, "urlopen", fake)
    monkeypatch.setattr(build_site, "fetch_markets", lambda previous: [])
    assert build_site.main(*paths) == 0

    down.add("two.example")
    assert build_site.main(*paths) == 0
    data = build_site.load_previous(paths[2])
    assert len(data["stories"]) == 2
    assert data["sources"][1]["stale"] is True

    before = Path(paths[2]).read_text(encoding="utf-8")
    down.add("one.example")
    assert build_site.main(*paths) == 1
    assert Path(paths[2]).read_text(encoding="utf-8") == before
