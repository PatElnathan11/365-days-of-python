import re
import html
import shutil
from pathlib import Path
from datetime import datetime

POSTS_DIR = Path("posts")
OUTPUT_DIR = Path("dist")

BASE_CSS = """
<style>
    :root { --bg: #0f172a; --card: #1e293b; --text: #e2e8f0; --muted: #94a3b8; --accent: #38bdf8; --border: #334155; }
    * { box-sizing: border-box; }
    body { font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); line-height: 1.7; max-width: 780px; margin: 0 auto; padding: 32px 20px; }
    header { border-bottom: 1px solid var(--border); padding-bottom: 20px; margin-bottom: 32px; display: flex; justify-content: space-between; align-items: center; }
    header a { color: var(--text); text-decoration: none; font-weight: 700; font-size: 1.25rem; }
    nav a { color: var(--accent); text-decoration: none; margin-left: 16px; font-size: 0.95rem; }
    .post-card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 20px 24px; margin-bottom: 20px; }
    .post-card h2 { margin: 0 0 8px 0; font-size: 1.35rem; }
    .post-card h2 a { color: var(--accent); text-decoration: none; }
    .post-card h2 a:hover { text-decoration: underline; }
    .meta { color: var(--muted); font-size: 0.85rem; margin-bottom: 10px; }
    .tag { display: inline-block; background: #0284c733; color: var(--accent); padding: 2px 10px; border-radius: 999px; font-size: 0.8rem; margin-right: 6px; text-decoration: none; }
    article h1 { font-size: 2rem; margin-bottom: 8px; color: #f8fafc; }
    article h2, article h3 { color: var(--accent); margin-top: 28px; }
    code { background: #020617; padding: 2px 6px; border-radius: 4px; font-family: monospace; color: #f472b6; }
    pre { background: #020617; padding: 16px; border-radius: 8px; overflow-x: auto; border: 1px solid var(--border); }
    pre code { background: none; padding: 0; color: #e2e8f0; }
    footer { margin-top: 48px; padding-top: 16px; border-top: 1px solid var(--border); color: var(--muted); font-size: 0.85rem; text-align: center; }
</style>
"""


def parse_frontmatter(raw_text: str) -> tuple[dict, str]:
    """Memisahkan blok frontmatter (---) dan isi konten Markdown."""
    metadata = {
        "title": "Tanpa Judul",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "tags": [],
        "summary": ""
    }

    if not raw_text.startswith("---"):
        return metadata, raw_text

    parts = raw_text.split("---", 2)
    if len(parts) < 3:
        return metadata, raw_text

    fm_lines = parts[1].strip().splitlines()
    body = parts[2].strip()

    for line in fm_lines:
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip().lower()
        val = val.strip()
        if key == "tags":
            metadata["tags"] = [t.strip().lower() for t in val.split(",") if t.strip()]
        else:
            metadata[key] = val

    return metadata, body


def render_inline(text: str) -> str:
    """Mengonversi sintaks inline Markdown (bold, italic, code, link)."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2" target="_blank">\1</a>', text)
    return text


def markdown_to_html(md_text: str) -> str:
    """Mengonversi body Markdown menjadi HTML."""
    lines = md_text.splitlines()
    out = []
    in_code = False
    list_type = None  # 'ul' atau 'ol'

    for line in lines:
        stripped = line.strip()

        if stripped.startswith("```"):
            if list_type:
                out.append(f"</{list_type}>")
                list_type = None
            if in_code:
                out.append("</code></pre>")
                in_code = False
            else:
                out.append("<pre><code>")
                in_code = True
            continue

        if in_code:
            out.append(html.escape(line))
            continue

        if stripped.startswith("- ") or stripped.startswith("* "):
            if list_type != "ul":
                if list_type:
                    out.append(f"</{list_type}>")
                out.append("<ul>")
                list_type = "ul"
            out.append(f"  <li>{render_inline(stripped[2:])}</li>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            if list_type != "ol":
                if list_type:
                    out.append(f"</{list_type}>")
                out.append("<ol>")
                list_type = "ol"
            item_text = re.sub(r"^\d+\.\s+", "", stripped)
            out.append(f"  <li>{render_inline(item_text)}</li>")
            continue

        if list_type:
            out.append(f"</{list_type}>")
            list_type = None

        if not stripped:
            continue

        if stripped.startswith("### "):
            out.append(f"<h3>{render_inline(stripped[4:])}</h3>")
        elif stripped.startswith("## "):
            out.append(f"<h2>{render_inline(stripped[3:])}</h2>")
        elif stripped.startswith("# "):
            out.append(f"<h1>{render_inline(stripped[2:])}</h1>")
        else:
            out.append(f"<p>{render_inline(stripped)}</p>")

    if list_type:
        out.append(f"</{list_type}>")

    return "\n".join(out)


def wrap_layout(title: str, content_html: str) -> str:
    """Membungkus konten ke dalam kerangka HTML penuh."""
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(title)} - My Static Blog</title>
    {BASE_CSS}
</head>
<body>
    <header>
        <a href="index.html">⚡ DevNotes Static Blog</a>
        <nav>
            <a href="index.html">Beranda</a>
        </nav>
    </header>
    <main>
        {content_html}
    </main>
    <footer>
        Dibangun otomatis menggunakan Python Static Site Generator (Day 031)
    </footer>
</body>
</html>
"""


def build_site():
    """Mengompilasi seluruh file Markdown di posts/ menjadi situs statis di dist/."""
    if not POSTS_DIR.exists():
        print(f" Error: Folder '{POSTS_DIR}' tidak ditemukan!")
        return

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True)

    md_files = sorted(POSTS_DIR.glob("*.md"))
    if not md_files:
        print(" Tidak ada file .md di dalam folder 'posts/'.")
        return

    posts_data = []

    for md_path in md_files:
        raw_content = md_path.read_text(encoding="utf-8")
        meta, md_body = parse_frontmatter(raw_content)
        body_html = markdown_to_html(md_body)
        slug = f"{md_path.stem}.html"

        tags_html = "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in meta["tags"])
        article_html = f"""
        <article>
            <h1>{html.escape(meta['title'])}</h1>
            <div class="meta">📅 {html.escape(meta['date'])} &nbsp; {tags_html}</div>
            <hr style="border: 0; border-top: 1px solid var(--border); margin: 20px 0;">
            {body_html}
        </article>
        """

        full_post_html = wrap_layout(meta["title"], article_html)
        (OUTPUT_DIR / slug).write_text(full_post_html, encoding="utf-8")

        posts_data.append({
            "title": meta["title"],
            "date": meta["date"],
            "tags": meta["tags"],
            "summary": meta["summary"],
            "slug": slug
        })

    # Urutkan artikel dari tanggal terbaru
    posts_data.sort(key=lambda p: p["date"], reverse=True)

    cards_html = []
    for post in posts_data:
        tags_html = "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in post["tags"])
        cards_html.append(f"""
        <div class="post-card">
            <h2><a href="{post['slug']}">{html.escape(post['title'])}</a></h2>
            <div class="meta">📅 {html.escape(post['date'])}</div>
            <p>{html.escape(post['summary'])}</p>
            <div>{tags_html}</div>
        </div>
        """)

    index_content = f"<h1>Artikel Terbaru ({len(posts_data)})</h1>\n" + "\n".join(cards_html)
    (OUTPUT_DIR / "index.html").write_text(wrap_layout("Beranda", index_content), encoding="utf-8")

    print("\n============================================================")
    print("  STATIC SITE GENERATOR BUILD REPORT  ")
    print("============================================================")
    print(f" Artikel Dikompilasi : {len(posts_data)} halaman")
    print(f" Folder Output       : {OUTPUT_DIR.resolve()}")
    print("  Halaman Utama       : dist/index.html")
    print("============================================================\n")


def main():
    print("=============================================")
    print(" PYTHON STATIC SITE GENERATOR (Day 031) ")
    print("=============================================")
    build_site()


if __name__ == "__main__":
    main()