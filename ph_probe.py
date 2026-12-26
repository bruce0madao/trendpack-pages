#!/usr/bin/env python3
"""Dev probe: is the Product Hunt Atom feed reachable + what does an entry look like?

Run:  python ph_probe.py     (dev tool, like sentinel/whale_probe.py)
"""
import time
import urllib.request
import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom"}
URL = "https://www.producthunt.com/feed"
UA = {"User-Agent": "trendpack/0.1 (research demo; stdlib urllib)"}


def main():
    t0 = time.time()
    try:
        req = urllib.request.Request(URL, headers=UA)
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read().decode("utf-8", "replace")
        print(f"feed: HTTP {r.status} {len(body)}B {time.time() - t0:.1f}s "
              f"ct={r.headers.get('Content-Type', '')[:40]}")
    except Exception as e:
        print(f"feed: ERR {type(e).__name__}: {e}  (offline fixture will cover)")
        return 1
    root = ET.fromstring(body)
    entries = root.findall("a:entry", NS)
    print(f"entries: {len(entries)}")
    for e in entries[:3]:
        t = (e.findtext("a:title", default="", namespaces=NS) or "").strip()
        link_el = e.find("a:link", NS)
        link = link_el.get("href") if link_el is not None else ""
        pub = (e.findtext("a:published", default="", namespaces=NS) or "").strip()
        content = (e.findtext("a:content", default="", namespaces=NS) or "").strip()
        cats = [c.text for c in e.findall("a:category", NS) if c.get("label")]
        print(f"- {t[:70]}\n  link={link}\n  pub={pub}\n  cats={cats}\n  content={content[:200]!r}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
