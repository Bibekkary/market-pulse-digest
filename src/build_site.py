from pathlib import Path

code = r'''from collections import defaultdict
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from src.filter_digest import build_filtered_digest


def generate_outputs(
    articles: list[dict],
    categories: dict[str, list[str]],
    digest_path: str = "DIGEST.md",
    html_path: str = "docs/index.html",
) -> None:
    now_utc = datetime.now(timezone.utc)
    updated_label = now_utc.strftime("%d %B %Y · %H:%M UTC")

    grouped: dict[str, list[dict]] = defaultdict(list)
    for article in articles:
        category = article.get("category") or "Other Market News"
        grouped[category].append(article)

    # Keep configured category order, then append any categories found in the feed.
    ordered_categories = list(categories.keys()) + [
        category for category in grouped if category not in categories
    ]

    # Preserve the Markdown digest used elsewhere in the repository.
    md_lines = [
        "# Market Pulse",
        "",
        f"_Last updated: {updated_label} · Total stories: {len(articles)}_",
        "",
    ]
    for category in ordered_categories:
        items = grouped.get(category, [])
        if not items:
            continue
        md_lines.extend([f"## {category}", ""])
        for article in items:
            title = (article.get("title") or "Untitled").replace("[", r"\[").replace("]", r"\]")
            link = article.get("link", "")
            source = article.get("source", "")
            published = article.get("published", "")
            meta = " · ".join(value for value in (source, published) if value)
            suffix = f" — _{meta}_" if meta else ""
            md_lines.append(f"- [{title}]({link}){suffix}")
        md_lines.append("")

    Path(digest_path).write_text(
        "\n".join(md_lines).strip() + "\n",
        encoding="utf-8",
    )

    # Build the GitHub Pages website.
    html_path_obj = Path(html_path)
    html_path_obj.parent.mkdir(parents=True, exist_ok=True)

    category_sections = []
    for category in ordered_categories:
        items = grouped.get(category, [])
        if not items:
            continue

        article_cards = []
        for article in items:
            title = escape(article.get("title") or "Untitled")
            href = escape(article.get("link") or "#", quote=True)
            source = escape(article.get("source") or "News source")
            published = escape(article.get("published") or "")
            article_cards.append(
                f"""
                <article class="news-item">
                    <div class="news-meta">
                        <span class="source-name">{source}</span>
                        <span>{published}</span>
                    </div>
                    <a class="news-title" href="{href}" target="_blank"
                       rel="noopener noreferrer">{title}</a>
                    <div class="read-link">Read original story <span aria-hidden="true">↗</span></div>
                </article>
                """
            )

        category_sections.append(
            f"""
            <section class="category-section" id="section-{escape(category.lower().replace(' ', '-').replace('&', 'and'))}"
                     data-category="{escape(category, quote=True)}">
                <div class="section-heading">
                    <div>
                        <p class="eyebrow">MARKET INTELLIGENCE</p>
                        <h2>{escape(category)}</h2>
                    </div>
                    <span class="section-count">{len(items)} stories</span>
                </div>
                <div class="news-grid">
                    {''.join(article_cards)}
                </div>
            </section>
            """
        )

    sections_html = "\n".join(category_sections)
    if not sections_html:
        sections_html = '<p class="empty-state">No matching stories were found in this update. Please check your RSS feeds and run the workflow again.</p>'

    category_buttons = [
        '<button class="filter-chip active" type="button" data-filter="all">All stories <span>'
        + str(len(articles))
        + "</span></button>"
    ]
    for category in ordered_categories:
        count = len(grouped.get(category, []))
        if count:
            category_buttons.append(
                f'<button class="filter-chip" type="button" data-filter="{escape(category, quote=True)}">'
                f'{escape(category)} <span>{count}</span></button>'
            )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#080e19">
  <meta name="description" content="India-first financial intelligence: Indian markets, economy, infrastructure and global market developments.">
  <title>Market Pulse | Financial Intelligence</title>
  <style>
    :root {{
      color-scheme: dark;
      --bg: #080e19;
      --panel: #101a2a;
      --panel-2: #142238;
      --line: #26364c;
      --text: #f1f6ff;
      --muted: #91a2ba;
      --blue: #39bdf4;
      --blue-soft: rgba(57,189,244,.12);
      --green: #38d9a4;
      --shadow: 0 18px 50px rgba(0,0,0,.18);
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      background:
        radial-gradient(ellipse at 15% -15%, rgba(24,92,145,.20), transparent 42%),
        var(--bg);
      color: var(--text);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.55;
    }}
    a {{ color: inherit; }}
    .site-header {{
      position: sticky; top: 0; z-index: 20;
      background: rgba(8,14,25,.94);
      border-bottom: 1px solid rgba(145,162,186,.18);
      backdrop-filter: blur(16px);
    }}
    .header-inner {{
      max-width: 1320px; margin: auto; padding: 14px 28px;
      display: flex; align-items: center; justify-content: space-between; gap: 24px;
    }}
    .brand {{ display: flex; align-items: center; gap: 13px; text-decoration: none; }}
    .brand-mark {{
      width: 44px; height: 44px; border-radius: 13px;
      display: grid; place-items: center;
      color: #06111d; font-size: 23px; font-weight: 900;
      background: linear-gradient(145deg, #66d9ff, #159bdc);
      box-shadow: 0 8px 24px rgba(35,174,232,.22);
    }}
    .brand-name {{ font-size: 15px; font-weight: 850; letter-spacing: .04em; }}
    .brand-sub {{ color: var(--muted); font-size: 10px; letter-spacing: .16em; }}
    .header-right {{ display: flex; align-items: center; gap: 18px; }}
    .status {{ color: var(--green); font-size: 11px; font-weight: 800; letter-spacing: .08em; }}
    .status-dot {{ display: inline-block; width: 8px; height: 8px; margin-right: 7px; border-radius: 50%; background: var(--green); box-shadow: 0 0 12px var(--green); }}
    .top-nav {{ display: flex; gap: 18px; }}
    .top-nav a {{ color: var(--muted); font-size: 12px; text-decoration: none; }}
    .top-nav a:hover {{ color: var(--blue); }}
    main {{ max-width: 1320px; margin: auto; padding: 46px 28px 80px; }}
    .hero {{ display: grid; grid-template-columns: 1.45fr .75fr; gap: 28px; align-items: end; margin-bottom: 30px; }}
    .eyebrow {{ margin: 0 0 9px; color: var(--blue); font-size: 11px; font-weight: 850; letter-spacing: .17em; }}
    h1 {{ margin: 0; max-width: 760px; font-size: clamp(34px, 5vw, 58px); line-height: 1.05; letter-spacing: -.045em; }}
    h1 span {{ color: var(--blue); }}
    .hero-copy {{ max-width: 690px; margin: 17px 0 0; color: var(--muted); font-size: 15px; }}
    .updated {{ margin-top: 17px; color: #71849f; font-size: 11px; letter-spacing: .04em; }}
    .hero-note {{
      padding: 20px; border: 1px solid var(--line); border-radius: 17px;
      background: linear-gradient(145deg, rgba(20,34,56,.95), rgba(13,23,38,.95));
      box-shadow: var(--shadow);
    }}
    .hero-note strong {{ display: block; font-size: 14px; margin-bottom: 7px; }}
    .hero-note p {{ margin: 0; color: var(--muted); font-size: 12px; }}
    .hero-note .india-label {{ color: var(--green); font-size: 10px; font-weight: 850; letter-spacing: .13em; margin-bottom: 10px; }}
    .section-title-row {{ display: flex; justify-content: space-between; align-items: end; gap: 18px; margin: 38px 0 15px; }}
    h2 {{ margin: 0; font-size: 22px; letter-spacing: -.025em; }}
    .section-description {{ margin: 5px 0 0; color: var(--muted); font-size: 12px; }}
    .priority-label {{ color: var(--green); font-size: 10px; font-weight: 850; letter-spacing: .1em; }}
    .market-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 13px; }}
    .market-card {{
      min-height: 126px; padding: 18px; border-radius: 15px;
      background: linear-gradient(150deg, var(--panel-2), var(--panel));
      border: 1px solid var(--line); box-shadow: var(--shadow);
    }}
    .market-card .ticker {{ color: var(--blue); font-size: 11px; font-weight: 850; letter-spacing: .08em; }}
    .market-card h3 {{ margin: 11px 0 4px; font-size: 17px; }}
    .market-card p {{ margin: 0; color: var(--muted); font-size: 11px; }}
    .market-card .data-note {{ margin-top: 12px; color: #71849f; font-size: 10px; }}
    .global-strip {{
      display: flex; align-items: center; flex-wrap: wrap; gap: 10px;
      padding: 15px 17px; border: 1px solid var(--line); border-radius: 14px;
      background: rgba(16,26,42,.7);
    }}
    .global-strip strong {{ margin-right: 8px; font-size: 11px; letter-spacing: .1em; }}
    .global-pill {{ padding: 6px 10px; border-radius: 8px; background: #17263b; color: #b6c5d8; font-size: 11px; }}
    .feed-toolbar {{ display: flex; gap: 12px; margin: 20px 0 14px; }}
    .search-box {{ flex: 1; position: relative; }}
    .search-box input {{
      width: 100%; min-height: 48px; padding: 0 16px 0 43px;
      color: var(--text); background: var(--panel); border: 1px solid #35516e;
      border-radius: 11px; outline: none; font: inherit; font-size: 13px;
    }}
    .search-box input:focus {{ border-color: var(--blue); box-shadow: 0 0 0 3px var(--blue-soft); }}
    .search-icon {{ position: absolute; left: 16px; top: 12px; color: var(--muted); }}
    .sort-select {{
      min-width: 155px; padding: 0 12px; color: var(--text);
      background: var(--panel); border: 1px solid var(--line); border-radius: 11px;
    }}
    .filter-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }}
    .filter-chip {{
      padding: 9px 12px; border: 1px solid var(--line); border-radius: 9px;
      color: #a9b9ce; background: #101a2a; cursor: pointer; font: inherit; font-size: 11px;
      transition: .18s ease;
    }}
    .filter-chip span {{ margin-left: 5px; color: var(--blue); }}
    .filter-chip:hover, .filter-chip.active {{ border-color: var(--blue); color: #eaf8ff; background: var(--blue-soft); }}
    .results-line {{ margin: 0 0 14px; color: var(--muted); font-size: 11px; }}
    .category-section {{ margin-top: 30px; }}
    .section-heading {{ display: flex; justify-content: space-between; align-items: end; gap: 15px; margin-bottom: 13px; }}
    .section-heading .eyebrow {{ margin-bottom: 4px; font-size: 9px; }}
    .section-heading h2 {{ font-size: 19px; }}
    .section-count {{ color: var(--muted); font-size: 11px; white-space: nowrap; }}
    .news-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; }}
    .news-item {{
      min-width: 0; padding: 17px 18px; border: 1px solid var(--line);
      border-radius: 13px; background: linear-gradient(145deg, #111d2e, #0e1726);
      transition: transform .18s ease, border-color .18s ease;
    }}
    .news-item:hover {{ transform: translateY(-2px); border-color: #3b7192; }}
    .news-meta {{ display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; color: #8294ad; font-size: 10px; }}
    .source-name {{ color: var(--blue); font-weight: 750; }}
    .news-title {{ display: block; margin-top: 11px; color: #e8f0fa; font-size: 14px; font-weight: 650; line-height: 1.5; text-decoration: none; }}
    .news-title:hover {{ color: var(--blue); }}
    .read-link {{ margin-top: 12px; color: #7f91aa; font-size: 10px; }}
    .empty-state {{ padding: 25px; color: var(--muted); border: 1px dashed var(--line); border-radius: 12px; }}
    .site-footer {{ max-width: 1320px; margin: auto; padding: 22px 28px 35px; border-top: 1px solid var(--line); color: #70829b; font-size: 10px; }}
    .hidden {{ display: none !important; }}
    @media (max-width: 900px) {{
      .hero {{ grid-template-columns: 1fr; }}
      .market-grid {{ grid-template-columns: repeat(2, 1fr); }}
      .top-nav {{ display: none; }}
    }}
    @media (max-width: 620px) {{
      .header-inner {{ padding: 11px 16px; }}
      main {{ padding: 30px 16px 55px; }}
      .header-right {{ gap: 0; }}
      .status {{ font-size: 9px; }}
      .market-grid {{ gap: 9px; }}
      .market-card {{ padding: 14px; min-height: 116px; }}
      .feed-toolbar {{ flex-direction: column; }}
      .sort-select {{ min-height: 44px; }}
      .news-grid {{ grid-template-columns: 1fr; }}
      .section-heading {{ align-items: start; }}
      .site-footer {{ padding-left: 16px; padding-right: 16px; }}
    }}
  </style>
</head>
<body>
  <header class="site-header">
    <div class="header-inner">
      <a class="brand" href="#">
        <div class="brand-mark">M</div>
        <div><div class="brand-name">MARKET PULSE</div><div class="brand-sub">FINANCIAL INTELLIGENCE</div></div>
      </a>
      <div class="header-right">
        <nav class="top-nav" aria-label="Main navigation">
          <a href="#india-markets">Indian markets</a>
          <a href="#global-markets">Global markets</a>
          <a href="#news-feed">News feed</a>
        </nav>
        <div class="status"><span class="status-dot"></span>NEWS MONITORING</div>
      </div>
    </div>
  </header>

  <main>
    <section class="hero">
      <div>
        <p class="eyebrow">INDIA-FIRST FINANCIAL INTELLIGENCE</p>
        <h1>Stay ahead of <span>the pulse.</span></h1>
        <p class="hero-copy">Your central destination for Indian financial markets, economic developments, infrastructure and business intelligence — with global markets in context.</p>
        <div class="updated">LAST UPDATED · {escape(updated_label)} · {len(articles)} STORIES COLLECTED</div>
      </div>
      <aside class="hero-note">
        <div class="india-label">● INDIA IS OUR PRIMARY FOCUS</div>
        <strong>Understand what moves the Indian economy.</strong>
        <p>Follow market-moving news, policy decisions, capital expenditure, industry trends and developments across Indian businesses.</p>
      </aside>
    </section>

    <section id="india-markets">
      <div class="section-title-row">
        <div><p class="eyebrow">INDIA · PRIMARY COVERAGE</p><h2>Indian Market Monitor</h2><p class="section-description">Core benchmarks and indicators to follow throughout the trading day.</p></div>
        <span class="priority-label">INDIA FIRST</span>
      </div>
      <div class="market-grid">
        <article class="market-card"><div class="ticker">NIFTY 50</div><h3>National benchmark</h3><p>India's broad-market pulse</p><div class="data-note">Price feed integration planned</div></article>
        <article class="market-card"><div class="ticker">SENSEX</div><h3>Benchmark index</h3><p>Large-cap market direction</p><div class="data-note">Price feed integration planned</div></article>
        <article class="market-card"><div class="ticker">BANK NIFTY</div><h3>Banking sector</h3><p>Financial-sector performance</p><div class="data-note">Price feed integration planned</div></article>
        <article class="market-card"><div class="ticker">INDIA VIX</div><h3>Market volatility</h3><p>Investor risk expectations</p><div class="data-note">Price feed integration planned</div></article>
      </div>
    </section>

    <section id="global-markets">
      <div class="section-title-row">
        <div><p class="eyebrow">GLOBAL · SECONDARY COVERAGE</p><h2>Global Market Watch</h2><p class="section-description">International benchmarks and commodities that can influence Indian markets.</p></div>
      </div>
      <div class="global-strip">
        <strong>TRACKING</strong>
        <span class="global-pill">S&amp;P 500</span><span class="global-pill">NASDAQ</span>
        <span class="global-pill">Dow Jones</span><span class="global-pill">Nikkei 225</span>
        <span class="global-pill">Gold</span><span class="global-pill">Crude Oil</span>
        <span class="global-pill">Bitcoin</span>
      </div>
    </section>

    <section id="news-feed">
      <div class="section-title-row">
        <div><p class="eyebrow">THE LATEST DEVELOPMENTS</p><h2>Market Intelligence Feed</h2><p class="section-description">Search and filter stories collected from your configured RSS sources.</p></div>
      </div>
      <div class="feed-toolbar">
        <label class="search-box">
          <span class="search-icon" aria-hidden="true">⌕</span>
          <input id="searchInput" type="search" placeholder="Search headlines or news sources..." aria-label="Search news">
        </label>
        <select id="sortSelect" class="sort-select" aria-label="Sort stories">
          <option value="default">Default order</option>
          <option value="title">Headline A–Z</option>
          <option value="source">News source A–Z</option>
        </select>
      </div>
      <div class="filter-row">{''.join(category_buttons)}</div>
      <p class="results-line" id="resultsLine">Showing {len(articles)} of {len(articles)} stories</p>
      <div id="newsSections">{sections_html}</div>
      <p class="empty-state hidden" id="noResults">No stories match your search. Try another keyword or category.</p>
    </section>
  </main>

  <footer class="site-footer">
    <strong>MARKET PULSE</strong> · Independent news aggregation dashboard. Headlines link to their original publishers.
    Market benchmark cards are placeholders until a verified market-data source is connected. News availability depends on configured RSS feeds.
  </footer>

  <script>
    (() => {{
      const searchInput = document.getElementById('searchInput');
      const sortSelect = document.getElementById('sortSelect');
      const filterButtons = [...document.querySelectorAll('.filter-chip')];
      const sections = [...document.querySelectorAll('.category-section')];
      const resultsLine = document.getElementById('resultsLine');
      const noResults = document.getElementById('noResults');
      const newsSections = document.getElementById('newsSections');
      let activeFilter = 'all';

      function applyFilters() {{
        const query = searchInput.value.trim().toLowerCase();
        let visibleCount = 0;
        let totalVisible = 0;

        sections.forEach(section => {{
          const categoryMatches = activeFilter === 'all' || section.dataset.category === activeFilter;
          const cards = [...section.querySelectorAll('.news-item')];

          cards.forEach(card => {{
            const matchesQuery = !query || card.textContent.toLowerCase().includes(query);
            const show = categoryMatches && matchesQuery;
            card.classList.toggle('hidden', !show);
            if (show) visibleCount++;
          }});

          const hasVisibleCards = cards.some(card => !card.classList.contains('hidden'));
          section.classList.toggle('hidden', !hasVisibleCards);
          totalVisible += cards.filter(card => !card.classList.contains('hidden')).length;
        }});

        resultsLine.textContent = `Showing ${{visibleCount}} stories`;
        noResults.classList.toggle('hidden', visibleCount !== 0);
        newsSections.classList.toggle('hidden', visibleCount === 0);
      }}

      filterButtons.forEach(button => {{
        button.addEventListener('click', () => {{
          activeFilter = button.dataset.filter;
          filterButtons.forEach(item => item.classList.toggle('active', item === button));
          applyFilters();
        }});
      }});

      searchInput.addEventListener('input', applyFilters);

      sortSelect.addEventListener('change', () => {{
        const mode = sortSelect.value;
        sections.forEach(section => {{
          const grid = section.querySelector('.news-grid');
          const cards = [...grid.querySelectorAll('.news-item')];
          cards.sort((a, b) => {{
            if (mode === 'title') return a.querySelector('.news-title').textContent.localeCompare(b.querySelector('.news-title').textContent);
            if (mode === 'source') return a.querySelector('.source-name').textContent.localeCompare(b.querySelector('.source-name').textContent);
            return 0;
          }});
          cards.forEach(card => grid.appendChild(card));
        }});
        applyFilters();
      }});
    }})();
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
'''

path = Path("/mnt/data/market_pulse_build_site.py")
path.write_text(code, encoding="utf-8")
print(f"Created {path} ({len(code.splitlines())} lines)")
