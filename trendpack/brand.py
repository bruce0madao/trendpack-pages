"""Brand voice profiles + brand-safety gate for generated content."""
import json
import pathlib
import re

BLOCKED = re.compile(
    r"\b(hate\s?speech|terror\w*|weapon\w*|exploit\s+of\s+victims|nsfw)\b", re.I
)


def default_voice():
    p = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "voice.example.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {
        "name": "TrendPack Demo Brand",
        "tone": "punchy, data-first, zero slop",
        "hashtags": ["#aitools", "#indie", "#buildinpublic", "#technews"],
        "banned_words": [],
    }


def is_safe(title, voice=None):
    """Brand-safety gate: hard-blocked topics never enter a pack."""
    if BLOCKED.search(title or ""):
        return False
    for w in (voice or {}).get("banned_words", []):
        if w and w.lower() in (title or "").lower():
            return False
    return True


def has_tags(voice, n=8):
    return list((voice or {}).get("hashtags", ["#tech"])[:n])
