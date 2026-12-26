"""Assemble + export content packs: JSON record + human markdown bundle."""
import datetime
import json
import pathlib

from . import config


def build(pack, out_dir=None):
    out = pathlib.Path(out_dir or (config.DATA_DIR / "packs"))
    out.mkdir(parents=True, exist_ok=True)
    date = datetime.date.today().isoformat()
    slug = "".join(c for c in pack["topic"]["title"].lower().replace(" ", "-")[:40] if c.isalnum() or c == "-")
    slug = slug.strip("-") or "topic"
    pjson = out / f"{date}_{slug}.json"
    pjson.write_text(json.dumps(pack, indent=2, ensure_ascii=False), encoding="utf-8")
    pm = out / f"{date}_{slug}.md"
    pm.write_text(render_markdown(pack), encoding="utf-8")
    return str(pjson), str(pm)


def render_markdown(pack):
    t = pack["topic"]
    lines = [f"# Content pack — {t['title'][:80]}", ""]
    lines.append(f"source: {t.get('source', '?')} · url: {t.get('url', '')}")
    lines.append(f"generator: {pack.get('generator', '?')} · tier: {pack.get('tier', '?')}")
    lines.append("")
    x = pack["platforms"].get("x", {})
    if x:
        lines.append("## X thread")
        for i, p in enumerate(x.get("posts", []), 1):
            lines.append(f"{i}. {p}  `({len(p)}/280)`")
        lines.append("")
    ig = pack["platforms"].get("instagram", {})
    if ig:
        lines.append("## Instagram caption")
        lines.append(ig.get("caption", ""))
        lines.append("")
    yt = pack["platforms"].get("youtube", {})
    if yt:
        lines.append("## YouTube")
        for i, tt in enumerate(yt.get("titles", []), 1):
            lines.append(f"title {i}: {tt}  `({len(tt)}/100)`")
        lines.append("")
        lines.append("60s script:")
        lines.extend("  " + b for b in yt.get("script_60s", []))
        lines.append("")
    tt_ = pack["platforms"].get("tiktok", {})
    if tt_:
        lines.append("## TikTok / Shorts")
        for i, h in enumerate(tt_.get("hooks", []), 1):
            lines.append(f"hook {i}: {h}  `({len(h)}/150)`")
        lines.append("")
        lines.extend(tt_.get("outline_30s", []))
        lines.append("")
    if pack.get("tier") == "FREE":
        lines.append("— FREE tier pack (TrendPack) —")
    return "\n".join(lines)
