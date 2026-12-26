"""Score + dedupe raw topics into a ranked list.

score = 0.5 * normalized heat (source_score/1000 capped) + 0.5 * freshness
(freshness decays with 6h half-life). Deterministic, testable, no ML.
"""
import time


def _freshness(ts, now):
    try:
        age_h = max(0.0, (now - int(ts)) / 3600.0)
    except (TypeError, ValueError):
        age_h = 0.0
    return 1.0 / (1.0 + age_h / 6.0)


def rank(raw, top_n=5, now=None):
    now = now or int(time.time())
    seen, out = set(), []
    for t in raw:
        title = (t.get("title") or "").strip()
        if not title:
            continue
        key = title.lower()[:60]
        if key in seen:
            continue
        seen.add(key)
        t = dict(t)
        heat = min(float(t.get("source_score", t.get("score", 0)) or 0), 1000.0)
        t["score"] = round(0.5 * (heat / 1000.0) + 0.5 * _freshness(t.get("ts", now), now), 4)
        out.append(t)
    out.sort(key=lambda x: x["score"], reverse=True)
    return out[:top_n]
