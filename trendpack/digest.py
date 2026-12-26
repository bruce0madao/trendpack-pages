"""Telegram daily-digest formatting (plain text, hard cap 4096 chars).

The team's current workflow is 'content pack -> TG channel -> manual post'
(cookie wall on FB/IG/X/YouTube auto-posting), so the digest is the delivery
surface. Plain text, no markdown, emoji section markers, truncation-safe.
"""
MAX_LEN = 4096


def digest(pack, tier="FREE"):
    t = pack["topic"]
    x = pack["platforms"].get("x", {}).get("posts", [])
    ig = pack["platforms"].get("instagram", {}).get("caption", "")
    yt_titles = pack["platforms"].get("youtube", {}).get("titles", [""])
    tt_hooks = pack["platforms"].get("tiktok", {}).get("hooks", [""])
    sections = [
        f"🔥 TrendPack daily | {t['title'][:90]}",
        f"🔗 {t.get('url', '')}",
    ]
    if x:
        sections.append("🧵 X THREAD:\n" + "\n".join(x))
    if ig:
        sections.append("📸 IG:\n" + ig[:1200])
    if yt_titles:
        sections.append("▶️ YT: " + yt_titles[0])
    if tt_hooks:
        sections.append("🎬 TT: " + tt_hooks[0])
    foot = f"—— generator: {pack.get('generator', '?')}"
    if tier == "FREE":
        foot += " · FREE tier (TrendPack)"
    sections.append(foot)
    body = "\n\n".join(sections)
    if len(body) > MAX_LEN:
        body = body[: MAX_LEN - 3] + "…"
    return body


def fits_in_one_message(body):
    return len(body) <= MAX_LEN
