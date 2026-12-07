
import json
from urllib.request import Request, urlopen
from urllib.parse import quote
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from html import escape


MARKETS = [
    {
        "symbol": "^NSEI",
        "name": "NIFTY 50",
        "description": "India's broad-market benchmark",
    },
    {
        "symbol": "^BSESN",
        "name": "SENSEX",
        "description": "BSE benchmark index",
    },
    {
        "symbol": "^NSEBANK",
        "name": "BANK NIFTY",
        "description": "Indian banking sector",
    },
    {
        "symbol": "^INDIAVIX",
        "name": "INDIA VIX",
        "description": "Market volatility indicator",
    },
]


def get_quote(symbol):
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        + quote(symbol, safe="")
        + "?range=1d&interval=1m"
    )

    request = Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    try:
        with urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        result = data["chart"]["result"][0]
        meta = result["meta"]

        price = meta.get("regularMarketPrice")
        previous = (
            meta.get("chartPreviousClose")
            or meta.get("previousClose")
        )

        if price is None:
            raise ValueError("Price unavailable")

        change = None
        if previous:
            change = ((price - previous) / previous) * 100

        timestamp = meta.get("regularMarketTime")

        if timestamp:
            updated = datetime.fromtimestamp(
                timestamp,
                ZoneInfo("Asia/Kolkata")
            ).strftime("%d %b, %H:%M IST")
        else:
            updated = "Time unavailable"

        return {
            "price": price,
            "change": change,
            "updated": updated,
            "available": True,
        }

    except Exception as error:
        print(f"Could not fetch {symbol}: {error}")

        return {
            "price": None,
            "change": None,
            "updated": "Currently unavailable",
            "available": False,
        }


def build_market_cards():

    cards = []

    for market in MARKETS:
        data = get_quote(market["symbol"])

        if data["available"]:
            price = f'{data["price"]:,.2f}'

            if data["change"] is not None:
                change = data["change"]
                sign = "+" if change >= 0 else ""

                change_html = (
                    f'<span class="market-change '
                    f'{"positive" if change >= 0 else "negative"}">'
                    f'{sign}{change:.2f}%</span>'
                )
            else:
                change_html = (
                    '<span class="market-change">Change unavailable</span>'
                )

            note = escape(data["updated"])

        else:
            price = "Unavailable"
            change_html = (
                '<span class="market-change">Data unavailable</span>'
            )
            note = "Please try again later"

        cards.append(
            f"""
            <article class="market-card">
                <div class="ticker">{escape(market["name"])}</div>
                <h3>{escape(market["description"])}</h3>
                <div class="market-value">{price}</div>
                {change_html}
                <div class="data-note">{note}</div>
            </article>
            """
        )

    return "\n".join(cards)
