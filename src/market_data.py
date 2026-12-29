from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html import escape
import json
import math
from urllib.parse import quote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    IST = ZoneInfo("Asia/Kolkata")
except ZoneInfoNotFoundError:  # Windows without the tzdata package
    IST = timezone(timedelta(hours=5, minutes=30), "IST")

MARKETS = [
    {"symbol": "^NSEI", "name": "NIFTY 50", "description": "India's broad-market benchmark"},
    {"symbol": "^BSESN", "name": "SENSEX", "description": "BSE benchmark index"},
    {"symbol": "^NSEBANK", "name": "BANK NIFTY", "description": "Indian banking sector"},
    {"symbol": "^INDIAVIX", "name": "INDIA VIX", "description": "Market volatility indicator"},
]

SECTORS = [
    ("^CNXIT", "IT"),
    ("^CNXAUTO", "Auto"),
    ("^CNXPHARMA", "Pharma"),
    ("^CNXFMCG", "FMCG"),
    ("^CNXMETAL", "Metal"),
    ("^CNXENERGY", "Energy"),
    ("^CNXREALTY", "Realty"),
    ("^CNXINFRA", "Infrastructure"),
    ("^CNXPSUBANK", "PSU Bank"),
    ("NIFTY_FIN_SERVICE.NS", "Financial Services"),
    ("^NSEMDCP50", "Midcap 50"),
    ("^NSMIDCP", "Next 50"),
]

# (symbol, name, group, unit)
GLOBAL_MARKETS = [
    ("^GSPC", "S&P 500", "United States", ""),
    ("^IXIC", "Nasdaq", "United States", ""),
    ("^DJI", "Dow Jones", "United States", ""),
    ("^TNX", "US 10Y Yield", "United States", "%"),
    ("^FTSE", "FTSE 100", "Europe & Asia", ""),
    ("^N225", "Nikkei 225", "Europe & Asia", ""),
    ("^HSI", "Hang Seng", "Europe & Asia", ""),
    ("INR=X", "USD / INR", "Europe & Asia", "₹"),
    ("GC=F", "Gold", "Commodities & crypto", "$"),
    ("SI=F", "Silver", "Commodities & crypto", "$"),
    ("BZ=F", "Brent Crude", "Commodities & crypto", "$"),
    ("BTC-USD", "Bitcoin", "Commodities & crypto", "$"),
]

HOSTS = ("query1.finance.yahoo.com", "query2.finance.yahoo.com")


def _fetch_chart(symbol: str, span: str, interval: str) -> dict:
    error: Exception | None = None
    for host in HOSTS:
        url = f"https://{host}/v8/finance/chart/{quote(symbol, safe='')}?range={span}&interval={interval}"
        try:
            request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(request, timeout=15) as response:
                data = json.loads(response.read().decode("utf-8"))
            result = data["chart"]["result"][0]
            if _number(result["meta"].get("regularMarketPrice")) is None:
                raise ValueError("Price unavailable")
            return result
        except Exception as exc:  # any failure here should only hide one quote
            error = exc
    raise error


def _number(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return float(value)


def _series(result: dict) -> list[list]:
    stamps = result.get("timestamp") or []
    quotes = (result.get("indicators") or {}).get("quote") or [{}]
    closes = quotes[0].get("close") or []
    return [[int(t), round(float(c), 2)] for t, c in zip(stamps, closes) if _number(c) is not None]


def _label(timestamp) -> str:
    if not timestamp:
        return "Time unavailable"
    return datetime.fromtimestamp(timestamp, IST).strftime("%d %b, %H:%M IST")


def _unavailable() -> dict:
    return {"price": None, "change": None, "updated": "Currently unavailable", "available": False}


def _build_quote(result: dict, previous: float | None) -> dict:
    meta = result["meta"]
    price = meta.get("regularMarketPrice")
    timestamp = meta.get("regularMarketTime")
    return {
        "price": price,
        "change": ((price - previous) / previous) * 100 if previous else None,
        "updated": _label(timestamp),
        "available": True,
        "previous": previous or None,
        "time": timestamp,
        "day_high": _number(meta.get("regularMarketDayHigh")),
        "day_low": _number(meta.get("regularMarketDayLow")),
        "year_high": _number(meta.get("fiftyTwoWeekHigh")),
        "year_low": _number(meta.get("fiftyTwoWeekLow")),
    }


def get_quote(symbol):
    """Latest quote with the day's intraday prices."""
    try:
        result = _fetch_chart(symbol, "1d", "5m")
        meta = result["meta"]
        previous = _number(meta.get("chartPreviousClose")) or _number(meta.get("previousClose"))
        data = _build_quote(result, previous)
        data["intraday"] = _series(result)
        return data
    except Exception as error:
        print(f"Could not fetch {symbol}: {error}")
        return _unavailable()


def _daily_previous(meta: dict, series: list[list]) -> float | None:
    """Previous close for a multi-day chart, where chartPreviousClose predates the range."""
    previous = _number(meta.get("previousClose"))
    if previous:
        return previous
    price = meta["regularMarketPrice"]
    percent = _number(meta.get("regularMarketChangePercent"))
    if percent is not None and percent > -100:
        return price / (1 + percent / 100)
    earlier = [point for point in series if not _same_day(point[0], meta)]
    return earlier[-1][1] if earlier else None


def _same_day(stamp: int, meta: dict) -> bool:
    offset = meta.get("gmtoffset") or 0
    now = meta.get("regularMarketTime") or 0
    return (stamp + offset) // 86400 == (now + offset) // 86400


def get_history(symbol):
    """Latest quote with one year of daily closing prices."""
    try:
        result = _fetch_chart(symbol, "1y", "1d")
        meta = result["meta"]
        series = _series(result)
        data = _build_quote(result, _daily_previous(meta, series))
        # Yahoo sometimes leaves the current day's bar empty.
        stamp = meta.get("regularMarketTime")
        if stamp:
            last = [int(stamp), round(float(data["price"]), 2)]
            if series and _same_day(series[-1][0], meta):
                series[-1] = [series[-1][0], last[1]]
            elif not series or stamp > series[-1][0]:
                series.append(last)
        data["daily"] = series
        return data
    except Exception as error:
        print(f"Could not fetch history for {symbol}: {error}")
        return _unavailable()


def _main_market(market: dict) -> dict:
    data = get_quote(market["symbol"])
    history = get_history(market["symbol"])
    if not data["available"]:
        data = history
    elif history["available"]:
        data["daily"] = history["daily"]
    return {**market, "group": "india", "unit": "", **data}


def _other_market(market: dict) -> dict:
    data = get_history(market["symbol"])
    if data["available"]:
        try:
            data["intraday"] = _series(_fetch_chart(market["symbol"], "1d", "15m"))
        except Exception as error:  # the daily chart still works without it
            print(f"Could not fetch intraday prices for {market['symbol']}: {error}")
    return {**market, **data}


def fetch_markets(previous: list[dict] | None = None) -> list[dict]:
    """Fetch every tracked market, reusing the last known quote when one fails."""
    others = [{"symbol": s, "name": n, "group": "sector", "unit": ""} for s, n in SECTORS]
    others += [{"symbol": s, "name": n, "group": "global", "section": g, "unit": u} for s, n, g, u in GLOBAL_MARKETS]

    with ThreadPoolExecutor(max_workers=6) as pool:
        main = list(pool.map(_main_market, MARKETS))
        rest = list(pool.map(_other_market, others))

    known = {m.get("symbol"): m for m in previous or [] if m.get("available")}
    markets = []
    for market in main + rest:
        old = known.get(market["symbol"])
        if not market["available"] and old:
            market = {**old, **{k: v for k, v in market.items() if k in ("name", "group", "section", "unit", "description")}, "stale": True}
        elif market["available"] and not market.get("daily") and old and old.get("daily"):
            market["daily"] = old["daily"]
        markets.append(market)
    return markets


def build_market_cards(markets: list[dict] | None = None):
    if markets is None:
        markets = [{**market, **get_quote(market["symbol"])} for market in MARKETS]

    cards = []
    for market in markets:
        if market.get("group", "india") != "india":
            continue
        if market["available"]:
            price = f'{market["price"]:,.2f}'
            change = market["change"]
            if change is not None:
                sign = "+" if change >= 0 else ""
                change_html = (
                    f'<span class="market-change {"positive" if change >= 0 else "negative"}">'
                    f"{sign}{change:.2f}%</span>"
                )
            else:
                change_html = '<span class="market-change">Change unavailable</span>'
            points = ""
            if market.get("previous"):
                diff = market["price"] - market["previous"]
                points = f'<span class="market-points">{diff:+,.2f} pts</span>'
            note = escape(market["updated"])
            if market.get("stale"):
                note += " · last known"
        else:
            price = "Unavailable"
            change_html = '<span class="market-change">Data unavailable</span>'
            points = ""
            note = "Please try again later"

        cards.append(
            f'<article class="market-card" data-symbol="{escape(market["symbol"], quote=True)}">'
            f'<div class="ticker">{escape(market["name"])}</div>'
            f'<p class="market-desc">{escape(market.get("description", ""))}</p>'
            f'<div class="market-value">{price}</div>'
            f'<div class="market-move">{change_html}{points}</div>'
            f'<div class="spark" aria-hidden="true"></div>'
            f'<div class="data-note">{note}</div>'
            "</article>"
        )
    return "\n".join(cards)
