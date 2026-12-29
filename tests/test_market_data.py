import io
import json

import pytest

from src import market_data


def serve(monkeypatch, payload):
    body = json.dumps(payload).encode("utf-8")
    monkeypatch.setattr(market_data, "urlopen", lambda request, timeout: io.BytesIO(body))


def chart(meta):
    return {"chart": {"result": [{"meta": meta}]}}


def test_quote_calculates_change_and_india_time(monkeypatch):
    # 1798531200 is 29 Dec 2026 08:00 UTC, which is 13:30 IST.
    serve(monkeypatch, chart({
        "regularMarketPrice": 110.0,
        "chartPreviousClose": 100.0,
        "regularMarketTime": 1798531200,
    }))
    quote = market_data.get_quote("^NSEI")
    assert quote["available"] is True
    assert quote["price"] == 110.0
    assert quote["change"] == pytest.approx(10.0)
    assert quote["updated"] == "29 Dec, 13:30 IST"


def test_quote_without_previous_close_has_no_change(monkeypatch):
    serve(monkeypatch, chart({"regularMarketPrice": 25000.5}))
    quote = market_data.get_quote("^NSEI")
    assert quote["available"] is True
    assert quote["change"] is None
    assert quote["updated"] == "Time unavailable"


@pytest.mark.parametrize("payload", [chart({}), {"chart": {"result": None}}, {}])
def test_bad_response_marks_quote_unavailable(monkeypatch, payload):
    serve(monkeypatch, payload)
    quote = market_data.get_quote("^NSEI")
    assert quote["available"] is False
    assert quote["price"] is None


def test_cards_show_direction_of_change(monkeypatch):
    serve(monkeypatch, chart({"regularMarketPrice": 99.0, "chartPreviousClose": 100.0}))
    html = market_data.build_market_cards()
    assert '<span class="market-change negative">-1.00%</span>' in html
    assert html.count('class="market-card"') == len(market_data.MARKETS)


def test_cards_render_when_quotes_are_unavailable(monkeypatch):
    serve(monkeypatch, {})
    html = market_data.build_market_cards()
    assert html.count("Data unavailable") == len(market_data.MARKETS)
