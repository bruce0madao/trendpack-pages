# TrendPack static site generator (stdlib only, no deps).
# Reads data/packs/*.md + latest digest and renders a plain-HTML site/ tree:
#   site/index.html           -> latest digest + pack list
#   site/packs/<slug>.html    -> each content pack, markdown-lite rendered
#
# Markdown-lite: headings, bold/italic, links, bullets, code fences.
# Deterministic, zero dependencies, runs anywhere python3 does.

import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
PACKS = ROOT / "data" / "packs"
SITE = ROOT / "site"

STYLE = """<style>
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:820px;margin:2rem auto;padding:0 1rem;line-height:1.6;color:#1a1a2e}
h1{border-bottom:2px solid #444;padding-bottom:.3rem}
a{color:#0b66c3}
pre{background:#f4f4f8;padding:.8rem;border-radius:6px;overflow-x:auto}
code{background:#f4f4f8;padding:.1rem .3rem;border-radius:4px}
pre code{background:none;padding:0}
.meta{color:#666;font-size:.9rem}
.pack{border:1px solid #ddd;border-radius:8px;padding:1rem;margin:1rem 0}
.dl{background:#eef6ff;border-left:4px solid #0b66c3;padding:.8rem 1rem;border-radius:4px;white-space:pre-wrap}
ul{padding-left:1.4rem}
</style>"""


def md_to_html(text: str) -> str:
    """Minimal markdown -> html. Good enough for content packs."""
    out = []
    in_code = False
    in_list = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("</pre>" if in_code else "<pre><code>")
            in_code = not in_code
            continue
        if in_code:
            out.append(html.escape(line))
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            if in_list:
                out.append("</ul>")
                in_list = False
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
            continue
        if re.match(r"^\s*[-*]\s+", line):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(re.sub(r'^\\s*[-*]\\s+', '', line))}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if line.strip() == "":
            out.append("")
            continue
        out.append(f"<p>{inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    if in_code:
        out.append("</pre>")
    return "\n".join(out)


def inline(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def page(title: str, body: str) -> str:
    return (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        f"<title>{html.escape(title)}</title>{STYLE}</head><body>\n{body}\n"
        "<footer class=\"meta\">TrendPack — hot topic to multi-platform content packs. "
        "FREE tier, auto-published daily by GitHub Actions.</footer>\n</body></html>\n"
    )


def main() -> None:
    SITE.mkdir(exist_ok=True)
    (SITE / "packs").mkdir(exist_ok=True)

    packs = sorted(PACKS.glob("*.md")) if PACKS.exists() else []
    latest_digest = ""
    if packs:
        latest = packs[-1]
        with open(latest, encoding="utf-8") as f:
            content = f.read()
        m = re.search(r"##\s*TG\s*Digest\n(.*?)(?:\n## |\Z)", content, re.S | re.I)
        if m:
            latest_digest = m.group(1).strip()
        else:
            # fallback: highlight the X thread (digest isn't embedded in pack files)
            m = re.search(r"##\s*X thread\n(.*?)(?:\n## |\Z)", content, re.S | re.I)
            if m:
                lines = [ln for ln in m.group(1).strip().splitlines() if ln.strip()]
                latest_digest = "\n".join(lines[:4])
        for p in packs:
            target = SITE / "packs" / (p.stem + ".html")
            target.write_text(
                page(f"TrendPack pack — {p.stem}", md_to_html(p.read_text(encoding="utf-8"))),
                encoding="utf-8",
            )

    pack_links = "\n".join(
        f'<li><a href="packs/{p.stem}.html">{p.stem}</a></li>' for p in packs[-30:][::-1]
    )
    body = f"""<h1>TrendPack — daily hot-topic content packs</h1>
<p>Auto-generated daily from live hot topics (HN / Reddit / Google Trends / Product Hunt,
fixture fallback). Each pack = X thread + IG caption + YouTube title/script + TikTok hook
+ Telegram digest. FREE tier: 1 topic/day, via TrendPack watermark.</p>
"""
    if latest_digest:
        body += f'<h2>Latest digest</h2><div class="dl">{html.escape(latest_digest)}</div>\n'
    if pack_links:
        body += f"<h2>Packs (newest first)</h2><ul>{pack_links}</ul>"
    (SITE / "index.html").write_text(page("TrendPack — daily content packs", body), encoding="utf-8")
    print(f"sitegen: {len(packs)} packs -> {SITE}")


if __name__ == "__main__":
    main()
