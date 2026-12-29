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


def test_keywords_match_whole_words_only():
    items = [
        {"title": "Mayor said the bridge will reopen", "link": "https://example.com/3", "published": "", "source": "Feed A"},
    ]
    result = filter_articles(items, SAMPLE_CATEGORIES)
    assert result[0]["category"] == "Other Market News"


def test_sorts_newest_first_and_undated_last():
    items = [
        {"title": "Undated story", "link": "https://example.com/u", "published": "not a date", "source": "Feed A"},
        {"title": "Older story", "link": "https://example.com/o", "published": "Mon, 07 Dec 2026 09:00:00 GMT", "source": "Feed A"},
        {"title": "Newer story", "link": "https://example.com/n", "published": "Tue, 08 Dec 2026 09:00:00 GMT", "source": "Feed A"},
    ]
    result = filter_articles(items, SAMPLE_CATEGORIES)
    assert [item["title"] for item in result] == ["Newer story", "Older story", "Undated story"]


def test_drops_items_without_title_or_link():
    items = [
        {"title": "", "link": "https://example.com/4"},
        {"title": "No link", "link": "  "},
    ]
    assert filter_articles(items, SAMPLE_CATEGORIES) == []
