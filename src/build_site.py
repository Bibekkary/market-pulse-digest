
from collections import defaultdict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from src.filter_digest import build_filtered_digest


def safe_url(value: str) -> str:
    """Only allow normal HTTP and HTTPS article links."""
    value = str(value or "").strip()
    try:
        parsed = urlsplit(value)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            return escape(value, quote=True)
    except ValueError:
        pass
    return "#"


def format_date(value: str) -> str:
    if not value:
        return "Date unavailable"
    try:
        dt = parsedate_to_datetime(value)
        return dt.strftime("%d %b %Y · %H:%M UTC")
    except (TypeError, ValueError, OverflowError):
        return escape(value)


def generate_outputs(
    articles: list[dict],
    categories: dict[str, list[str]],
    digest_path: str = "DIGEST.md",
    html_path: str = "docs/index.html",
) -> None:

    now = datetime.now(timezone.utc)
    now_utc = now.strftime("%d %B %Y · %H:%M UTC")

    grouped = defaultdict(list)

    for article in articles:
        category = article.get("category") or "Other Market News"
        grouped[category].append(article)

    ordered_categories = list(categories.keys()) + [
        category for category in grouped if category not in categories
    ]

    # --------------------------------------------------
    # 1. Generate Markdown digest
    # --------------------------------------------------

    md_lines = [
        "# Market Pulse Digest",
        "",
        f"_Last updated: {now_utc} · Total stories: {len(articles)}_",
        "",
    ]

    for category in ordered_categories:
        items = grouped.get(category, [])
        if not items:
            continue

        md_lines.extend([f"## {category}", ""])

        for article in items:
            title = article["title"].replace("[", "\\[").replace("]", "\\]")
            link = article["link"]
            source = article.get("source", "")
            published = article.get("published", "")

            metadata = " · ".join(
                item for item in [source, published] if item
            )

            suffix = f" — _{metadata}_" if metadata else ""
            md_lines.append(f"- [{title}]({link}){suffix}")

        md_lines.append("")

    Path(digest_path).write_text(
        "\n".join(md_lines).strip() + "\n",
        encoding="utf-8",
    )

    # --------------------------------------------------
    # 2. Prepare website content
    # --------------------------------------------------

    html_path_obj = Path(html_path)
    html_path_obj.parent.mkdir(parents=True, exist_ok=True)

    sections = []
    category_buttons = []

    for index, category in enumerate(ordered_categories):
        items = grouped.get(category, [])
        if not items:
            continue

        category_safe = escape(category, quote=True)

        category_buttons.append(
            f'<button class="filter-btn" '
            f'data-filter="{category_safe}">'
            f'{escape(category)} '
            f'<span>{len(items)}</span></button>'
        )

        for article in items:
            title = escape(str(article.get("title", "Untitled")))
            link = safe_url(article.get("link", ""))
            source = escape(str(article.get("source", "Unknown source")))
            published = escape(str(article.get("published", "")))
            date_display = format_date(
                str(article.get("published", ""))
            )
            category_text = escape(category, quote=True)

            sections.append(
                f"""
                <article class="news-card"
                    data-category="{category_text}"
                    data-search="{escape(
                        (str(article.get("title", "")) + " " +
                         str(article.get("source", ""))).lower(),
                        quote=True
                    )}">

                    <div class="article-top">
                        <span class="article-category">
                            {escape(category)}
                        </span>
                        <span class="article-source">{source}</span>
                    </div>

                    <h3>
                        <a href="{link}" target="_blank"
                           rel="noopener noreferrer">{title}</a>
                    </h3>

                    <div class="article-bottom">
                        <span class="article-date">
                            {date_display}
                        </span>
                        <a class="read-link" href="{link}"
                           target="_blank"
                           rel="noopener noreferrer">
                           Read story ↗
                        </a>
                    </div>
                </article>
                """
            )

    body_sections = "\n".join(sections)

    if not body_sections:
        body_sections = """
        <div class="empty-state">
            <div class="empty-icon">◈</div>
            <h3>No stories available</h3>
            <p>New articles will appear when your RSS feeds are updated.</p>
        </div>
        """

    category_html = "\n".join(category_buttons)

    category_count = len([c for c in ordered_categories if grouped.get(c)])

    # --------------------------------------------------
    # 3. Generate complete HTML dashboard
    # --------------------------------------------------

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<meta name="theme-color" content="#080d18">
<meta name="description"
content="Market Pulse Digest - Financial markets, infrastructure and global business intelligence.">

<title>Market Pulse Digest | Financial Intelligence</title>

<style>

:root {{
    --bg: #080d18;
    --surface: #101827;
    --surface2: #151f30;
    --border: #263348;
    --text: #edf3fc;
    --muted: #8d9bb0;
    --accent: #38bdf8;
    --accent-soft: rgba(56,189,248,.12);
    --green: #34d399;
    --radius: 14px;
}}

* {{
    box-sizing: border-box;
}}

html {{
    scroll-behavior: smooth;
}}

body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: Inter, -apple-system, BlinkMacSystemFont,
                 "Segoe UI", sans-serif;
    line-height: 1.6;
}}

a {{
    color: inherit;
    text-decoration: none;
}}

button, input, select {{
    font: inherit;
}}

button {{
    cursor: pointer;
}}

.container {{
    width: min(1200px, calc(100% - 40px));
    margin: auto;
}}

/* HEADER */

.topbar {{
    position: sticky;
    top: 0;
    z-index: 20;
    background: rgba(8,13,24,.92);
    backdrop-filter: blur(18px);
    border-bottom: 1px solid var(--border);
}}

.nav {{
    height: 72px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
}}

.brand {{
    display: flex;
    align-items: center;
    gap: 12px;
}}

.brand-icon {{
    width: 42px;
    height: 42px;
    display: grid;
    place-items: center;
    border-radius: 12px;
    background: linear-gradient(135deg,#0284c7,#38bdf8);
    color: white;
    font-size: 23px;
    font-weight: 800;
}}

.brand-name {{
    font-size: 16px;
    font-weight: 750;
    letter-spacing: -.4px;
}}

.brand-sub {{
    color: var(--muted);
    font-size: 11px;
    letter-spacing: 1.2px;
    text-transform: uppercase;
}}

.nav-right {{
    display: flex;
    align-items: center;
    gap: 16px;
}}

.live-status {{
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--green);
    font-size: 12px;
    font-weight: 650;
}}

.live-dot {{
    width: 8px;
    height: 8px;
    background: var(--green);
    border-radius: 50%;
    box-shadow: 0 0 12px var(--green);
}}

/* HERO */

.hero {{
    padding: 54px 0 35px;
}}

.eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    color: var(--accent);
    font-size: 11px;
    font-weight: 750;
    letter-spacing: 1.8px;
    text-transform: uppercase;
}}

.hero h1 {{
    margin: 12px 0;
    font-size: clamp(32px,5vw,49px);
    line-height: 1.12;
    letter-spacing: -1.8px;
}}

.hero h1 span {{
    color: var(--accent);
}}

.hero-description {{
    max-width: 620px;
    color: var(--muted);
    font-size: 15px;
}}

.updated {{
    color: var(--muted);
    font-size: 12px;
    margin-top: 20px;
}}

/* STAT CARDS */

.stats {{
    display: grid;
    grid-template-columns: repeat(3,1fr);
    gap: 16px;
    margin: 15px 0 38px;
}}

.stat-card {{
    padding: 22px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    transition: border-color .2s, transform .2s;
}}

.stat-card:hover {{
    border-color: var(--accent);
    transform: translateY(-2px);
}}

.stat-label {{
    color: var(--muted);
    font-size: 12px;
    font-weight: 600;
}}

.stat-value {{
    margin-top: 8px;
    font-size: 30px;
    font-weight: 750;
    letter-spacing: -1px;
}}

.stat-note {{
    margin-top: 3px;
    color: var(--green);
    font-size: 11px;
}}

/* NEWS SECTION */

.section-heading {{
    display: flex;
    justify-content: space-between;
    align-items: end;
    gap: 20px;
    margin-bottom: 20px;
}}

.section-heading h2 {{
    margin: 0;
    font-size: 23px;
    letter-spacing: -.6px;
}}

.section-heading p {{
    margin: 5px 0 0;
    color: var(--muted);
    font-size: 12px;
}}

/* SEARCH AND FILTERS */

.controls {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 20px;
}}

.search-wrap {{
    flex: 1;
    position: relative;
}}

.search-icon {{
    position: absolute;
    left: 15px;
    top: 50%;
    transform: translateY(-50%);
    color: var(--muted);
    pointer-events: none;
}}

.search-input {{
    width: 100%;
    height: 46px;
    padding: 0 15px 0 42px;
    border: 1px solid var(--border);
    border-radius: 10px;
    background: var(--surface);
    color: var(--text);
    outline: none;
}}

.search-input:focus {{
    border-color: var(--accent);
}}

.sort-select {{
    height: 46px;
    padding: 0 13px;
    border: 1px solid var(--border);
    border-radius: 10px;
    background: var(--surface);
    color: var(--text);
    outline: none;
}}

.filter-list {{
    display: flex;
    flex-wrap: wrap;
    gap: 9px;
    margin-bottom: 24px;
}}

.filter-btn {{
    padding: 8px 13px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--surface);
    color: var(--muted);
    font-size: 12px;
    transition: all .2s;
}}

.filter-btn span {{
    margin-left: 5px;
    color: var(--accent);
}}

.filter-btn:hover,
.filter-btn.active {{
    border-color: var(--accent);
    background: var(--accent-soft);
    color: var(--text);
}}

/* NEWS CARDS */

.news-grid {{
    display: grid;
    grid-template-columns: repeat(2,minmax(0,1fr));
    gap: 14px;
}}

.news-card {{
    min-width: 0;
    padding: 21px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    transition: transform .2s, border-color .2s;
    animation: appear .35s ease both;
}}

.news-card:hover {{
    border-color: rgba(56,189,248,.65);
    transform: translateY(-3px);
}}

.article-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
}}

.article-category {{
    padding: 4px 9px;
    border-radius: 5px;
    background: var(--accent-soft);
    color: var(--accent);
    font-size: 10px;
    font-weight: 700;
}}

.article-source {{
    color: var(--muted);
    font-size: 11px;
}}

.news-card h3 {{
    margin: 17px 0;
    font-size: 16px;
    line-height: 1.55;
    font-weight: 650;
    letter-spacing: -.2px;
}}

.news-card h3 a:hover {{
    color: var(--accent);
}}

.article-bottom {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding-top: 13px;
    border-top: 1px solid var(--border);
}}

.article-date {{
    color: var(--muted);
    font-size: 10px;
}}

.read-link {{
    color: var(--accent);
    font-size: 11px;
    font-weight: 700;
    white-space: nowrap;
}}

.empty-state {{
    grid-column: 1/-1;
    padding: 60px 20px;
    text-align: center;
    background: var(--surface);
    border: 1px dashed var(--border);
    border-radius: var(--radius);
}}

.empty-icon {{
    color: var(--accent);
    font-size: 35px;
}}

.empty-state p {{
    color: var(--muted);
    font-size: 13px;
}}

.no-results {{
    display: none;
    color: var(--muted);
    text-align: center;
    padding: 45px 10px;
    grid-column: 1/-1;
}}

.result-count {{
    margin: 0 0 16px;
    color: var(--muted);
    font-size: 12px;
}}

/* FOOTER */

footer {{
    margin-top: 65px;
    padding: 27px 0;
    border-top: 1px solid var(--border);
    color: var(--muted);
    font-size: 11px;
}}

.footer-inner {{
    display: flex;
    justify-content: space-between;
    gap: 15px;
    flex-wrap: wrap;
}}

footer strong {{
    color: var(--text);
}}

/* ANIMATIONS */

@keyframes appear {{
    from {{
        opacity: 0;
        transform: translateY(8px);
    }}
    to {{
        opacity: 1;
        transform: translateY(0);
    }}
}}

/* RESPONSIVE */

@media(max-width:760px) {{
    .container {{
        width: min(100% - 28px,1200px);
    }}

    .hero {{
        padding-top: 38px;
    }}

    .stats {{
        gap: 9px;
    }}

    .stat-card {{
        padding: 15px 12px;
    }}

    .stat-value {{
        font-size: 24px;
    }}

    .news-grid {{
        grid-template-columns: 1fr;
    }}

    .controls {{
        flex-direction: column;
        align-items: stretch;
    }}

    .section-heading {{
        align-items: start;
        flex-direction: column;
    }}
}}

@media(max-width:430px) {{
    .brand-sub {{
        font-size: 9px;
    }}

    .brand-name {{
        font-size: 14px;
    }}

    .live-status {{
        font-size: 10px;
    }}

    .stats {{
        grid-template-columns: 1fr 1fr;
    }}

    .stat-card:last-child {{
        grid-column: 1/-1;
    }}
}}

</style>
</head>

<body>

<header class="topbar">
    <div class="container nav">

        <a class="brand" href="#">
            <div class="brand-icon">M</div>
            <div>
                <div class="brand-name">MARKET PULSE</div>
                <div class="brand-sub">Financial Intelligence</div>
            </div>
        </a>

        <div class="nav-right">
            <div class="live-status">
                <span class="live-dot"></span>
                NEWS MONITORING
            </div>
        </div>

    </div>
</header>

<main class="container">

    <section class="hero">

        <div class="eyebrow">
            ◈ YOUR FINANCIAL NEWS TERMINAL
        </div>

        <h1>
            Understand the markets.<br>
            <span>Stay ahead of the pulse.</span>
        </h1>

        <p class="hero-description">
            Your centralized destination for financial markets,
            Indian infrastructure, economic developments and
            global business intelligence.
        </p>

        <div class="updated">
            LAST UPDATED · {now_utc}
        </div>

    </section>

    <section class="stats">

        <div class="stat-card">
            <div class="stat-label">TOTAL STORIES</div>
            <div class="stat-value">{len(articles):,}</div>
            <div class="stat-note">Collected from configured feeds</div>
        </div>

        <div class="stat-card">
            <div class="stat-label">NEWS CATEGORIES</div>
            <div class="stat-value">{category_count}</div>
            <div class="stat-note">Organized by market themes</div>
        </div>

        <div class="stat-card">
            <div class="stat-label">NEWS SOURCES</div>
            <div class="stat-value">RSS</div>
            <div class="stat-note">Automated news collection</div>
        </div>

    </section>

    <section id="news">

        <div class="section-heading">
            <div>
                <div class="eyebrow">THE LATEST UPDATES</div>
                <h2>Market Intelligence Feed</h2>
                <p>Explore the latest developments across your selected topics.</p>
            </div>
        </div>

        <div class="controls">

            <div class="search-wrap">
                <span class="search-icon">⌕</span>
                <input
                    id="searchInput"
                    class="search-input"
                    type="search"
                    placeholder="Search headlines or news sources..."
                    aria-label="Search news"
                >
            </div>

            <select id="sortSelect" class="sort-select"
                    aria-label="Sort articles">
                <option value="default">Default order</option>
                <option value="az">Title A–Z</option>
            </select>

        </div>

        <div class="filter-list">
            <button class="filter-btn active"
                    data-filter="all">
                All stories <span>{len(articles)}</span>
            </button>
            {category_html}
        </div>

        <div class="result-count" id="resultCount">
            Showing {len(articles)} stories
        </div>

        <div class="news-grid" id="newsGrid">
            {body_sections}
            <div class="no-results" id="noResults">
                <h3>No matching stories found</h3>
                <p>Try another search term or category.</p>
            </div>
        </div>

    </section>

</main>

<footer>
    <div class="container footer-inner">
        <div>
            <strong>MARKET PULSE DIGEST</strong>
            <br>
            Financial news aggregation and market intelligence.
        </div>
        <div>
            Automatically generated · {now_utc}
            <br>
            Always verify information with original sources.
        </div>
    </div>
</footer>

<script>

const searchInput = document.getElementById("searchInput");
const sortSelect = document.getElementById("sortSelect");
const newsGrid = document.getElementById("newsGrid");
const resultCount = document.getElementById("resultCount");
const noResults = document.getElementById("noResults");
const filterButtons = document.querySelectorAll(".filter-btn");

let activeCategory = "all";

function applyFilters() {{

    const query = searchInput.value.toLowerCase().trim();
    const cards = Array.from(
        document.querySelectorAll(".news-card")
    );

    let visible = [];

    cards.forEach(card => {{

        const category = card.dataset.category;
        const searchable = card.dataset.search || "";

        const categoryMatch =
            activeCategory === "all" ||
            category === activeCategory;

        const searchMatch =
            searchable.includes(query);

        if (categoryMatch && searchMatch) {{
            visible.push(card);
        }}
    }});

    if (sortSelect.value === "az") {{
        visible.sort((a, b) =>
            a.querySelector("h3").textContent.localeCompare(
                b.querySelector("h3").textContent
            )
        );
    }}

    cards.forEach(card => {{
        card.style.display = "none";
    }});

    visible.forEach(card => {{
        card.style.display = "";
        newsGrid.appendChild(card);
    }});

    noResults.style.display =
        visible.length === 0 ? "block" : "none";

    resultCount.textContent =
        `Showing ${{visible.length}} of ${{cards.length}} stories`;
}}

searchInput.addEventListener("input", applyFilters);
sortSelect.addEventListener("change", applyFilters);

filterButtons.forEach(button => {{

    button.addEventListener("click", () => {{

        filterButtons.forEach(item =>
            item.classList.remove("active")
        );

        button.classList.add("active");

        activeCategory = button.dataset.filter;
        applyFilters();
    }});
}});

</script>

</body>
</html>
"""

    html_path_obj.write_text(html_doc, encoding="utf-8")


def main() -> None:
    articles, categories = build_filtered_digest()
    generate_outputs(articles, categories)
    print(f"Generated digest with {len(articles)} articles.")


if __name__ == "__main__":
    main()
