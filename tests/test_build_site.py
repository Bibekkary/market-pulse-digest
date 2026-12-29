from src import build_site

CATEGORIES = {"Markets": ["nifty"], "Empty Category": ["unused"]}


def render(tmp_path, monkeypatch, articles):
    monkeypatch.setattr(build_site, "build_market_cards", lambda: "<p>sample quotes</p>")
    digest = tmp_path / "DIGEST.md"
    page = tmp_path / "docs" / "index.html"
    build_site.generate_outputs(articles, CATEGORIES, str(digest), str(page))
    return digest.read_text(encoding="utf-8"), page.read_text(encoding="utf-8")


def article(title):
    return {
        "title": title,
        "link": "https://example.com/story",
        "published": "Tue, 29 Dec 2026 10:00:00 GMT",
        "source": "Feed A",
        "category": "Markets",
    }


def test_decodes_double_encoded_entities():
    assert build_site.clean_feed_text("Oil &amp;amp; gas") == "Oil & gas"


def test_writes_digest_and_dashboard(tmp_path, monkeypatch):
    digest, page = render(tmp_path, monkeypatch, [article("Nifty closes higher")])
    assert "## Markets" in digest
    assert "- [Nifty closes higher](https://example.com/story)" in digest
    assert "Nifty closes higher" in page
    assert "<p>sample quotes</p>" in page


def test_omits_categories_without_stories(tmp_path, monkeypatch):
    digest, page = render(tmp_path, monkeypatch, [article("Nifty closes higher")])
    assert "Empty Category" not in digest
    assert 'data-category="Empty Category"' not in page


def test_escapes_html_in_headlines(tmp_path, monkeypatch):
    _, page = render(tmp_path, monkeypatch, [article("<script>alert(1)</script>")])
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
