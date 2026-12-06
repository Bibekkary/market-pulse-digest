from collections import defaultdict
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
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    grouped: dict[str, list[dict]] = defaultdict(list)

    for art in articles:
        cat = art.get("category") or "Other Market News"
        grouped[cat].append(art)

    ordered_categories = list(categories.keys()) + [
        c for c in grouped.keys() if c not in categories
    ]

    # 1. Build DIGEST.md
    md_lines = [
        "# Market Pulse Digest",
        "",
        f"_Last updated: {now_utc} • Total stories: {len(articles)}_",
        "",
    ]
    for cat in ordered_categories:
        items = grouped.get(cat, [])
        if not items:
            continue
        md_lines.append(f"## {cat}")
        md_lines.append("")
        for art in items:
            title = art["title"].replace("[", "\\[").replace("]", "\\]")
            link = art["link"]
            source = art.get("source", "")
            pub = art.get("published", "")
            meta = " • ".join(p for p in [source, pub] if p)
            suffix = f" — _{meta}_" if meta else ""
            md_lines.append(f"- [{title}]({link}){suffix}")
        md_lines.append("")

    Path(digest_path).write_text("\n".join(md_lines).strip() + "\n", encoding="utf-8")

    # 2. Build docs/index.html
    html_out = Path(html_path)
    html_out.parent.mkdir(parents=True, exist_ok=True)

    sections_html: list[str] = []
    for cat in ordered_categories:
        items = grouped.get(cat, [])
        if not items:
            continue
        cards = []
        for art in items:
            t = escape(art["title"])
            href = escape(art["link"], quote=True)
            src = escape(art.get("source", ""))
            pub = escape(art.get("published", ""))
            meta_txt = " • ".join(p for p in [src, pub] if p)
            cards.append(
                f'<li><a href="{href}" target="_blank" rel="noopener noreferrer">{t}</a>'
                f'<span class="meta">{meta_txt}</span></li>'
            )
        sections_html.append(
            f'<section class="card"><h2>{escape(cat)} <span class="count">{len(items)}</span></h2>'
            f'<ul>{"".join(cards)}</ul></section>'
        )

    body_sections = "\n".join(sections_html) or '<p class="empty">No matching stories found in this run.</p>'

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Market Pulse Digest</title>
  <style>
    :root {{
      --bg: #0f172a;
      --panel: #1e293b;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --border: #334155;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      padding: 1.5rem 1rem 3rem;
    }}
    .wrap {{
      max-width: 860px;
      margin: 0 auto;
    }}
    header {{
      margin-bottom: 1.5rem;
      border-bottom: 1px solid var(--border);
      padding-bottom: 1rem;
    }}
    h1 {{ margin: 0 0 0.35rem; font-size: 1.75rem; }}
    .sub {{ color: var(--muted); font-size: 0.9rem; }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1rem 1.25rem;
      margin-bottom: 1rem;
    }}
    .card h2 {{
      margin: 0 0 0.75rem;
      font-size: 1.15rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }}
    .count {{
      font-size: 0.8rem;
      color: var(--accent);
      background: rgba(56, 189, 248, 0.12);
      padding: 0.15rem 0.55rem;
      border-radius: 999px;
    }}
    ul {{ list-style: none; padding: 0; margin: 0; }}
    li {{ padding: 0.55rem 0; border-top: 1px solid rgba(148, 163, 184, 0.14); }}
    li:first-child {{ border-top: none; padding-top: 0; }}
    a {{ color: var(--accent); text-decoration: none; font-weight: 500; }}
    a:hover {{ text-decoration: underline; }}
    .meta {{ display: block; color: var(--muted); font-size: 0.8rem; margin-top: 0.15rem; }}
    .empty {{ color: var(--muted); }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>Market Pulse Digest</h1>
      <div class="sub">Updated {escape(now_utc)} &bull; {len(articles)} articles</div>
    </header>
    {body_sections}
  </div>
</body>
</html>
"""
    html_out.write_text(html_doc, encoding="utf-8")


def main() -> None:
    articles, categories = build_filtered_digest()
    generate_outputs(articles, categories)
    print(f"Generated digest with {len(articles)} articles.")


if __name__ == "__main__":
    main()
