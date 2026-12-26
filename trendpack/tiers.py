"""Tier gating: what FREE / PRO / AGENCY may request (limits + actions)."""
from .config import TIERS


def allowed(request, tier):
    """Check a pack request {platforms:[...], brands:N} against tier limits."""
    t = TIERS.get(tier)
    if t is None:
        return {"tier": tier, "allowed": False, "reasons": [f"unknown tier {tier}"], "limits": {}}
    reasons = []
    for p in request.get("platforms", []):
        if p not in t["platforms"]:
            reasons.append(f"platform '{p}' locked at {tier}")
    brands = request.get("brands", 1)
    if brands > t["brands"]:
        reasons.append(f"{tier} allows {t['brands']} brand(s), requested {brands}")
    if request.get("llm") and not t["llm"]:
        reasons.append("LLM upgrade locked at FREE (template mode only)")
    return {
        "tier": tier,
        "allowed": not reasons,
        "reasons": reasons,
        "limits": {
            "price_usd": t["price"],
            "topics_per_day": t["topics_per_day"],
            "platforms": t["platforms"],
            "brands": t["brands"],
            "llm": t["llm"],
        },
    }


def gate(tier, action):
    """Point-action gates: llm / api / export / watermark."""
    t = TIERS.get(tier)
    if t is None:
        return {"tier": tier, "action": action, "allowed": False, "reason": "unknown tier"}
    table = {
        "llm": t["llm"],
        "api": "api" in t["platforms"],
        "export_csv": "api" in t["platforms"],
        "no_watermark": t["watermark"] == "",
    }
    allowed = bool(table.get(action))
    return {"tier": tier, "action": action, "allowed": allowed,
            "reason": None if allowed else f"'{action}' requires a higher tier"}
