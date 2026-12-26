"""Optional LLM upgrade — OpenRouter free pool via stdlib urllib.

If OPENROUTER_API_KEY + OPENROUTER_MODEL are set, the writer can be upgraded
from deterministic template mode to LLM rewrites. On ANY failure (no key,
network, 4xx/5xx, SSL) it returns None and the caller stays in template mode
— the demo must never crash because of the network (team convention from
ModelPulse: seed/offline fallback).
"""
import json
import urllib.request

OPENROUTER_CHAT = "https://openrouter.ai/api/v1/chat/completions"


def available(cfg):
    return bool(cfg.get("OPENROUTER_API_KEY") and (cfg.get("OPENROUTER_MODELS") or cfg.get("OPENROUTER_MODEL")))


def _models(cfg):
    """Ordered, de-duped fallback list. Uses OPENROUTER_MODELS (split list); if
    that's empty, wraps a single OPENROUTER_MODEL. Never treats the raw
    comma-joined string as one model."""
    ms = list(cfg.get("OPENROUTER_MODELS") or [])
    if not ms:
        ms = [cfg["OPENROUTER_MODEL"]] if cfg.get("OPENROUTER_MODEL") else []
    seen, out = set(), []
    for m in ms:
        if m and m not in seen:
            seen.add(m)
            out.append(m)
    return out


def rewrite(pack, system, user, cfg, timeout=90):
    """LLM-rewrite a template pack's platforms in brand voice.

    Tries the model list in order (first success wins) so a 429/SSL on one free
    model doesn't kill the upgrade. Returns (rewritten_pack, model_used) or
    (None, None) if every model fails / none configured — the caller stays in
    template mode, so the demo never crashes on the network.
    """
    if not available(cfg):
        return None, None
    key = cfg["OPENROUTER_API_KEY"]
    for model in _models(cfg):
        rewritten = _rewrite_one(pack, system, user, key, model, timeout)
        if rewritten is not None:
            return rewritten, model
    return None, None


def _rewrite_one(pack, system, user, key, model, timeout):
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": 700,
        "temperature": 0.7,
    }).encode("utf-8")
    req = urllib.request.Request(
        OPENROUTER_CHAT,
        data=payload,
        method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
        if not text.strip():
            return None
        m = _extract_json(text)
        if not m:
            # No parseable JSON -> this is NOT an honest upgrade. Return None so the
            # caller tries the next model; if all fail, the pack stays template-mode.
            return None
        rewritten = json.loads(json.dumps(pack))  # deep copy, stdlib-only
        rewritten["generator"] = f"llm:{model}"
        # LLM returns a JSON mapping platform->text; apply what parses, keep structure.
        for plat in ("x", "instagram", "youtube", "tiktok"):
            if plat in rewritten.get("platforms", {}) and plat in m:
                body = m[plat]
                if plat == "x":
                    rewritten["platforms"]["x"]["posts"] = _as_posts(body)
                elif plat == "instagram":
                    rewritten["platforms"]["instagram"]["caption"] = str(body)[:2200]
                elif plat == "youtube" and isinstance(body, dict):
                    if "titles" in body:
                        rewritten["platforms"]["youtube"]["titles"] = _as_posts(body["titles"])
                    if "script_60s" in body:
                        rewritten["platforms"]["youtube"]["script_60s"] = _as_posts(body["script_60s"])
                elif plat == "tiktok" and isinstance(body, dict):
                    if "hooks" in body:
                        rewritten["platforms"]["tiktok"]["hooks"] = _as_posts(body["hooks"])
        return rewritten
    except Exception:
        return None


def _as_posts(v):
    if isinstance(v, list):
        return [str(x) for x in v]
    return [str(v)]


def _extract_json(text):
    """First {...} block in the text (LLMs love prose-wrapped JSON)."""
    s, e = text.find("{"), text.rfind("}")
    if s == -1 or e <= s:
        return None
    try:
        return json.loads(text[s:e + 1])
    except json.JSONDecodeError:
        return None
