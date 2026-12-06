from src.filter_digest import filter_articles


SAMPLE_CATEGORIES = {
    "Macro & Rates": ["fed", "inflation", "treasury"],
    "Tech & AI": ["ai", "semiconductor"],
}


def test_removes_duplicate_articles():
    items = [
        {"title": "Fed Holds Rates Steady", "link": "https://example.com/1", "published": "Mon, 01 Dec 2026 10:00:00 GMT", "source": "Feed A"},
        {"title": "fed holds rates steady!", "link": "https://example.com/2", "published": "Mon, 01 Dec 2026 09:00:00 GMT", "source": "Feed B"},
    ]
    result = filter_articles(items, SAMPLE_CATEGORIES)
    assert len(result) == 1
    assert result[0]["category"] == "Macro & Rates"


def test_case_insensitive_keyword_matching():
    items = [
        {"title": "GLOBAL AI CHIP DEMAND RISES", "link": "https://example.com/ai", "published": "Mon, 01 Dec 2026 10:00:00 GMT", "source": "Feed A"},
    ]
    result = filter_articles(items, SAMPLE_CATEGORIES)
    assert len(result) == 1
    assert result[0]["category"] == "Tech & AI"


def test_uncategorized_fallback():
    items = [
        {"title": "Local Harbor Opens New Ferry Pier", "link": "https://example.com/pier", "published": "Mon, 01 Dec 2026 10:00:00 GMT", "source": "Feed A"},
    ]
    result = filter_articles(items, SAMPLE_CATEGORIES)
    assert len(result) == 1
    assert result[0]["category"] == "Other Market News"


def test_empty_input_returns_empty_list():
    assert filter_articles([], SAMPLE_CATEGORIES) == []
