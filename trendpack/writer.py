"""Platform content generators — deterministic 'anti-slop' template engine.

Structure over prose: each platform gets a fixed, checkable skeleton
(X thread 4x<=280, IG caption <=2200, YT 2x<=100 titles + 60s script,
3x<=150 TikTok hooks + 5-beat outline). LLM mode (llm.py) rewrites the
SAME structure in brand voice; structure stays enforced either way.
"""
from .config import PLATFORM_LIMITS
from . import brand as _brand


def _clip(text, limit):
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    sp = cut.rfind(" ")
    return (cut[:sp] if sp > 0 else cut) + "…"


# ---------------- X thread ----------------
def x_thread(topic, voice, tier):
    t = topic
    posts = [
        f"{t['title'][:80]} — the numbers that matter, before everyone else explains it badly. 🧵",
        f"[1/3] What happened: {t.get('facts', [''])[0] if t.get('facts') else t['title'][:60]}. Source: {t.get('url', '')[:55]}",
        "[2/3] Why it matters: solo builders who move on the second-order effect win the quarter. One action beats ten opinions.",
        "[3/3] Our take: watch the next 48h of follow-up. The follow-on is where the opportunity hides. Follow for the daily breakdown.",
    ]
    posts = [_clip(p, PLATFORM_LIMITS["x_post"]) for p in posts]
    if tier == "FREE":
        posts[-1] = _clip(posts[-1] + " via TrendPack", PLATFORM_LIMITS["x_post"])
    return {
        "platform": "x",
        "char_limit": PLATFORM_LIMITS["x_post"],
        "posts": posts,
        "all_within_limit": all(len(p) <= PLATFORM_LIMITS["x_post"] for p in posts),
    }


# ---------------- Instagram ----------------
def ig_caption(topic, voice, tier):
    t = topic
    cap = (
        f"🚨 {t['title'][:120]}\n\n"
        "What actually happened:\n"
        + "\n".join("• " + f for f in (t.get("facts") or ["see link in bio"])[:3])
        + "\n\nWhy you should care: the second-order effect is where solo creators get asymmetric wins this quarter."
        + f"\nFull breakdown: {t.get('url', 'link in bio')}\n\n"
        + " ".join(_brand.has_tags(voice, 8))
    )
    cap = _clip(cap, PLATFORM_LIMITS["ig_caption"])
    if tier == "FREE":
        cap = _clip(cap + " via TrendPack", PLATFORM_LIMITS["ig_caption"])
    return {
        "platform": "instagram",
        "char_limit": PLATFORM_LIMITS["ig_caption"],
        "caption": cap,
        "within_limit": len(cap) <= PLATFORM_LIMITS["ig_caption"],
    }


# ---------------- YouTube ----------------
def yt_pack(topic, voice, tier):
    t = topic
    titles = _clip(
        f"{t['title'][:62]} — what it means for solo builders", PLATFORM_LIMITS["yt_title"]
    )
    titles2 = _clip(
        f"Why '{t['title'][:40]}' is the story of the week (and what to do about it)",
        PLATFORM_LIMITS["yt_title"],
    )
    script = [
        f"0-8s HOOK: {titles}",
        "8-25s SETTING: " + "; ".join((t.get("facts") or [])[:2]) + f" ({t.get('url', '')})",
        "25-50s CORE: three implications — pricing, distribution, defensibility. Each = one concrete action.",
        "50-60s CTA: 'New pack every morning — follow so you see the next one first.'",
    ]
    return {
        "platform": "youtube",
        "char_limit": PLATFORM_LIMITS["yt_title"],
        "titles": [titles, titles2],
        "script_60s": script,
        "titles_within_limit": all(len(x) <= PLATFORM_LIMITS["yt_title"] for x in (titles, titles2)),
    }


# ---------------- TikTok / Shorts ----------------
def tt_pack(topic, voice, tier):
    t = topic
    hooks = [
        f"Stop scrolling — {t['title'][:60]}. Here's the 10-second version. 👀",
        "Nobody is talking about THIS angle of " + t["title"][:45] + ", but it changes the math.",
        "POV: you saw " + t["title"][:45] + " before it hit the front page. Here's the play.",
    ]
    hooks = [_clip(h, PLATFORM_LIMITS["tt_hook"]) for h in hooks]
    beats = [
        "beat1 (0-2s): hook on screen + first fact",
        "beat2 (2-8s): what happened — one number, one source",
        "beat3 (8-15s): why it matters to YOU (viewer POV)",
        "beat4 (15-22s): the one concrete action",
        "beat5 (22-30s): CTA + 'follow for the daily breakdown'",
    ]
    return {
        "platform": "tiktok",
        "char_limit": PLATFORM_LIMITS["tt_hook"],
        "hooks": hooks,
        "outline_30s": beats,
        "within_limit": all(len(h) <= PLATFORM_LIMITS["tt_hook"] for h in hooks),
    }


def generate(topic, platforms=("x", "instagram", "youtube", "tiktok"),
            voice=None, tier="FREE", llm_model=None):
    if not _brand.is_safe(topic.get("title"), voice):
        raise ValueError(f"brand-safety gate blocked topic: {topic.get('title')[:60]}")
    voice = voice or _brand.default_voice()
    pack = {
        "topic": {
            "title": topic["title"],
            "url": topic.get("url", ""),
            "source": topic.get("source", ""),
            "score": topic.get("score", 0),
            "facts": topic.get("facts", []),
        },
        "tier": tier,
        "generator": f"llm:{llm_model}" if llm_model else "template",
        "platforms": {},
    }
    if "x" in platforms:
        pack["platforms"]["x"] = x_thread(topic, voice, tier)
    if "instagram" in platforms:
        pack["platforms"]["instagram"] = ig_caption(topic, voice, tier)
    if "youtube" in platforms:
        pack["platforms"]["youtube"] = yt_pack(topic, voice, tier)
    if "tiktok" in platforms:
        pack["platforms"]["tiktok"] = tt_pack(topic, voice, tier)
    return pack
