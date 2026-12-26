"""TrendPack config: stdlib env loading, tier definitions, platform limits."""
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
FIXTURES_DIR = ROOT / "fixtures"


def _load_env_file():
    """Load .env (KEY=VALUE lines) into os.environ without overwriting real env."""
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load():
    _load_env_file()
    _m = os.environ.get("OPENROUTER_MODEL", "")
    models = [x.strip() for x in _m.split(",") if x.strip()]
    return {
        "OPENROUTER_API_KEY": os.environ.get("OPENROUTER_API_KEY", ""),
        "OPENROUTER_MODEL": _m,
        "OPENROUTER_MODELS": models,
        "SUBS_SECRET": os.environ.get("SUBS_SECRET", "dev-secret-trendpack"),
        "LIVE": os.environ.get("TRENDPACK_LIVE", "0") == "1",
    }


# 3-tier monetization (see README): FREE = acquisition, PRO = solo creator,
# AGENCY = multi-brand operators. Prices mirror the validated $0-99/mo band
# of repurposing/content tools (Opus Clip $15, Predis $19, WaveGen $49).
TIERS = {
    "FREE": {"price": 0, "topics_per_day": 1, "platforms": ["tg_digest"],
             "brands": 1, "llm": False, "watermark": " via TrendPack"},
    "PRO": {"price": 9, "topics_per_day": 5,
            "platforms": ["x", "instagram", "youtube", "tiktok", "tg_digest"],
            "brands": 1, "llm": True, "watermark": ""},
    "AGENCY": {"price": 29, "topics_per_day": 50,
               "platforms": ["x", "instagram", "youtube", "tiktok", "tg_digest", "api"],
               "brands": 10, "llm": True, "watermark": ""},
}

# Hard per-platform char limits enforced by writer checks.
PLATFORM_LIMITS = {
    "x_post": 280,
    "ig_caption": 2200,
    "yt_title": 100,
    "tt_hook": 150,
}
