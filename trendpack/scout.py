"""Hot-topic scouts: Hacker News top, Reddit hot, Google Trends RSS,
Product Hunt daily launches (public Atom feed).

Every fetch degrades gracefully to the offline fixture so demos never crash
(no network, WAF, SSL flake — the team's known OpenRouter/SSL pattern).
"""
import html
import json
import pathlib
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

UA = {"User-Agent": "trendpack/0.1 (research demo; stdlib urllib)"}
FIXTURES_SUBDIR = "fixtures"


def _get_json(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _get_text(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def scan_hn(limit=15):
    """HN front page (Firebase API, free, no auth)."""
    ids = _get_json("https://hacker-news.firebaseio.com/v0/topstories.json")[:limit]
    out = []
    for i in ids:
        try:
            it = _get_json(f"https://hacker-news.firebaseio.com/v0/item/{i}.json")
        except Exception:
            continue
        if not it:
            continue
        out.append({
            "title": it.get("title", ""),
            "url": it.get("url") or f"https://news.ycombinator.com/item?id={i}",
            "score": it.get("score", 0),
            "source": "hackernews",
            "source_score": min(it.get("score", 0), 5000),
            "ts": it.get("time", 0),
            "facts": [
                f"{it.get('score', 0)} points on HN",
                f"{it.get('descendants', 0)} comments",
            ],
        })
    return out


def scan_reddit(limit=20):
    """r/programming hot (JSON endpoint, no auth)."""
    data = _get_json(f"https://www.reddit.com/r/programming/hot.json?limit={limit}")
    out = []
    for ch in data.get("data", {}).get("children", []):
        d = ch.get("data", {})
        out.append({
            "title": d.get("title", ""),
            "url": "https://reddit.com" + d.get("permalink", ""),
            "score": d.get("score", 0),
            "source": f"reddit:r/{d.get('subreddit', '?')}",
            "source_score": min(d.get("score", 0), 1000),
            "ts": int(d.get("created_utc", 0)),
            "facts": [f"{d.get('score', 0)} upvotes on r/{d.get('subreddit', '?')}"],
        })
    return out


def scan_trends(geo="US"):
    """Google Trends RSS (free, no auth)."""
    xml_text = _get_text(f"https://trends.google.com/trending/rss?geo={geo}")
    root = ET.fromstring(xml_text)
    out = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        vol = (item.findtext("trends.google.com/rss/trendingRatio") or "").strip()
        if not title:
            continue
        out.append({
            "title": title,
            "url": f"https://trends.google.com/trending?geo={geo}",
            "score": 0,
            "source": f"googletrends:{geo}",
            "source_score": 100,
            "ts": int(time.time()),
            "facts": ([f"trending ratio {vol}"] if vol else [f"trending in {geo}"]),
        })
    return out


def _strip_html(s):
    """Collapse an HTML fragment (PH feed content) to one-line plain text."""
    s = html.unescape(s or "")
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def scan_producthunt(limit=20):
    """Product Hunt daily launches via the public Atom feed (free, no auth).

    Live-verified 2026-12-19: HTTP 200, ~50 entries, application/atom+xml,
    ~1.5-2s. The PH homepage is WAF-blocked (403) — use the feed only.
    The feed carries no vote counts, so ranking gets a fixed source_score=300
    (mid-pack by design) and facts carry the launch date + tagline.
    """
    NS = {"a": "http://www.w3.org/2005/Atom"}
    xml_text = _get_text("https://www.producthunt.com/feed")
    root = ET.fromstring(xml_text)
    out = []
    for e in root.findall("a:entry", NS)[:limit]:
        title = (e.findtext("a:title", default="", namespaces=NS) or "").strip()
        if not title:
            continue
        link_el = e.find("a:link", NS)
        link = link_el.get("href") if link_el is not None else "https://www.producthunt.com"
        published = (e.findtext("a:published", default="", namespaces=NS) or "").strip()
        ts = 0
        if published:
            try:
                ts = int(datetime.fromisoformat(published).timestamp())
            except ValueError:
                pass
        tagline_html = re.search(r"<p>(.*?)</p>", e.findtext("a:content", default="", namespaces=NS) or "", re.S)
        tagline = _strip_html(tagline_html.group(1) if tagline_html else (e.findtext("a:content", default="", namespaces=NS) or ""))[:120]
        facts = []
        if published:
            facts.append(f"launched on Product Hunt {published[:10]}")
        if tagline:
            facts.append(tagline)
        out.append({
            "title": f"Product Hunt launch: {title}" + (f" — {tagline}" if tagline else ""),
            "url": link,
            "score": 0,
            "source": "producthunt",
            "source_score": 300,
            "ts": ts,
            "facts": facts or ["launched on Product Hunt"],
        })
    return out


def load_fixture():
    p = (
        pathlib.Path(__file__).resolve().parent.parent
        / FIXTURES_SUBDIR
        / "topics.json"
    )
    return json.loads(p.read_text(encoding="utf-8"))


def scan(sources=("hn", "reddit", "trends", "ph"), limit=5, offline=False):
    """Return (raw_topics, notes). Empty raw -> fixture fallback (offline-safe)."""
    raw, notes = [], []
    if not offline:
        runners = {
            "hn": lambda: scan_hn(limit),
            "reddit": lambda: scan_reddit(limit),
            "trends": lambda: scan_trends(),
            "ph": lambda: scan_producthunt(limit),
        }
        for name in sources:
            try:
                got = runners.get(name, lambda: [])()
                raw.extend(got)
                if got:
                    notes.append(f"{name}:{len(got)}")
            except Exception as e:  # WAF/SSL/flaky -> note, keep going
                notes.append(f"{name}:ERR {type(e).__name__}")
    if not raw:
        raw = load_fixture()
        notes.append("fixture-fallback")
    return raw, notes
