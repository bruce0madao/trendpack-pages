#!/usr/bin/env python3
"""TrendPack CLI — hot topic -> multi-platform content pack, Telegram delivery.

Zero-dependency (stdlib) demos, offline-safe (fixture fallback):
  python main.py --scan-demo     # scan + rank hot topics (live, fixture fallback)
  python main.py --ph-demo       # Product Hunt daily launches (Atom feed, fixture fallback)
  python main.py --pack-demo     # 4-platform content pack for #1 topic
  python main.py --digest-demo   # Telegram daily digest message
  python main.py --tiers-demo    # FREE/PRO/AGENCY gating
  python main.py --subs-demo     # HMAC subscription keys + 403 + rotation
  python main.py --metrics-demo  # JSONL event log + rolling report
  python main.py --once          # end-to-end: scan->rank->pack->digest->metrics
  python main.py --serve         # local status/packs endpoint self-test (exits)
Flags: --offline forces fixtures; --port N for --serve; --limit N for scans.
"""
import argparse
import json
import sys
import threading
import urllib.request as ur
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from trendpack import (
    brand,
    config,
    digest,
    llm,
    metrics,
    pack as packmod,
    rank,
    scout,
    subs,
    tiers,
    writer,
)


def banner(s):
    print(f"\n===== {s} " + "=" * max(2, 60 - len(s)))


def scan_topics(args, top_n=5):
    raw, notes = scout.scan(limit=args.limit, offline=args.offline)
    top = rank.rank(raw, top_n=top_n)
    return top, notes


def print_topics(top, notes):
    for i, t in enumerate(top, 1):
        print(f"{i}. [{t.get('source', '?')} score={t.get('score')}] {t['title'][:72]}")
        for f in t.get("facts", [])[:2]:
            print(f"     · {f}")
    print("scan notes:", "; ".join(notes) if notes else "live sources ok")


def make_pack(top, args, tier="FREE"):
    voice = brand.default_voice()
    pack = writer.generate(
        top[0],
        platforms=["x", "instagram", "youtube", "tiktok"],
        voice=voice,
        tier=tier,
    )
    if args.llm:
        cfg = config.load()
        if llm.available(cfg):
            system = f"You are a content writer for brand '{voice.get('name', '?')}' ({voice.get('tone', '?')}). " \
                     "Rewrite the pack in that voice. Output STRICT JSON: " \
                     '{"x": ["post1","post2","post3","post4"], "instagram": "caption text", ' \
                     '"youtube": {"titles": ["t1","t2"], "script_60s": ["beat","beat","beat","beat"]}, ' \
                     '"tiktok": {"hooks": ["h1","h2","h3"]}}'
            user = json.dumps(pack, ensure_ascii=False)
            rewritten, model = llm.rewrite(pack, system, user, cfg)
            if rewritten is not None:
                pack = rewritten
        else:
            print("note: --llm requested but no OPENROUTER_API_KEY/MODEL -> staying in template mode")
    jp, pm = packmod.build(pack)
    return pack, jp, pm


def demo_scan(args):
    banner("SCAN (hot topics: HN / Reddit / GoogleTrends / ProductHunt, fixture fallback)")
    top, notes = scan_topics(args)
    print_topics(top, notes)
    return top


def demo_ph(args):
    banner("PH (Product Hunt daily launches via Atom feed, fixture fallback)")
    got = []
    try:
        got = scout.scan_producthunt(args.limit)
        print(f"live PH feed: {len(got)} entries")
    except Exception as e:
        print(f"live PH feed: ERR {type(e).__name__}: {e} -> fixture fallback")
    shown = 0
    for t in got[:args.limit]:
        print(f"- [{t['source']}] {t['title'][:100]}")
        for f in t.get("facts", [])[:2]:
            print(f"   · {f}")
        shown += 1
    if not got:
        for t in [x for x in scout.load_fixture() if x.get("source") == "producthunt"]:
            print(f"- [fixture:{t['source']}] {t['title'][:100]}")
            shown += 1
    print(f"ph notes: {'live ok' if got else 'fixture-fallback'} ({shown} shown)")
    return got


def demo_pack(top, args):
    banner("PACK (x / ig / yt / tt, template mode, FREE tier)")
    pack, jp, pm = make_pack(top, args)
    print(packmod.render_markdown(pack))
    print("wrote:", jp)
    print("      ", pm)
    return pack


def demo_digest(pack, args):
    banner("DIGEST (Telegram message, hard cap 4096 chars)")
    d = digest.digest(pack, tier="FREE")
    print(f"chars={len(d)} fits_one_message={digest.fits_in_one_message(d)}")
    print("-" * 40)
    print(d)
    return d


def demo_tiers(args):
    banner("TIERS (FREE $0 / PRO $9 / AGENCY $29)")
    req = {"platforms": ["x", "instagram", "youtube", "tiktok"], "brands": 1, "llm": True}
    for tier in ("FREE", "PRO", "AGENCY"):
        r = tiers.allowed(req, tier)
        print(f"{tier:6} -> allowed={r['allowed']} reasons={r['reasons'][:2]} "
              f"limits={{price:${r['limits'].get('price_usd')}, topics/day:{r['limits'].get('topics_per_day')}, brands:{r['limits'].get('brands')}}}")
    for tier in ("FREE", "PRO", "AGENCY"):
        for action in ("llm", "api", "no_watermark"):
            g = tiers.gate(tier, action)
            print(f"  gate {action:13} @ {tier:6} -> {g['allowed']}" + ("" if g["allowed"] else f" ({g['reason']})"))


def demo_subs(args):
    banner("SUBS (HMAC keys: mint / verify / 403 / rotate)")
    s = subs.Sub(config.load()["SUBS_SECRET"])
    good = s.mint("suiyuan", "PRO", days=30)
    print("minted PRO key:", good[:44] + "…")
    print("verify good    :", s.verify(good))
    tampered = good[:-4] + "zzzz"
    print("verify tampered:", s.verify(tampered))
    expired = s.mint("late_payer", "PRO", days=-1)
    print("verify expired :", s.verify(expired))
    s2 = s.rotate("rotated-secret-2")
    print("after rotation, old key:", s2.verify(good))


def demo_metrics(top, args):
    banner("METRICS (JSONL event log + rolling report)")
    m = metrics.Metrics()
    m.record("scan_done", topics=len(top))
    m.record("pack_created", topic=top[0]["title"][:50] if top else "fixture")
    m.record("digest_built", chars=200)
    rep = m.report()
    print("report:", json.dumps(rep, ensure_ascii=False))


def demo_once(args):
    banner("ONCE (end-to-end: scan -> rank -> pack -> digest -> metrics)")
    top, notes = scan_topics(args)
    print("topic #1:", top[0]["title"][:80])
    m = metrics.Metrics()
    m.record("scan_done", topics=len(top), notes=";".join(notes))
    pack, jp, pm = make_pack(top, args, tier="FREE")
    m.record("pack_created", topic=top[0]["title"][:50], file=jp)
    d = digest.digest(pack, tier="FREE")
    m.record("digest_built", chars=len(d))
    print(packmod.render_markdown(pack)[:1500])
    print("--- TG digest preview (first 400 chars) ---")
    print(d[:400])
    print("pack files:", jp, pm)
    print("metrics:", json.dumps(m.report(), ensure_ascii=False))


class _Handler(BaseHTTPRequestHandler):
    """Local status/packs surface (127.0.0.1 only). /status = tiers JSON,
    / = markdown bundle listing. The real public surface is an approval item."""

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == "/status":
            body = json.dumps({
                "service": "trendpack",
                "tiers": {k: {"price_usd": v["price"], "platforms": v["platforms"]} for k, v in config.TIERS.items()},
            }, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
        else:
            pdir = config.DATA_DIR / "packs"
            files = sorted(x.name for x in pdir.glob("*.md")) if pdir.exists() else []
            body = ("\n".join(files) if files else "no packs yet (run: python main.py --once)").encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)


def demo_serve(args):
    banner(f"SERVE (self-test on 127.0.0.1:{args.port}, exits)")
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), _Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    ok = True
    for path in ("/status", "/"):
        try:
            with ur.urlopen(f"http://127.0.0.1:{args.port}{path}", timeout=5) as r:
                body = r.read().decode("utf-8")
                print(f"{path:8} -> HTTP {r.status} ({len(body)}B)")
                print("   ", body[:160].replace("\n", " | "))
        except Exception as e:
            ok = False
            print(f"{path:8} -> ERROR {type(e).__name__}: {e}")
    srv.shutdown()
    print("serve self-test:", "PASS" if ok else "FAIL")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description="TrendPack CLI (stdlib only)")
    for f in ("scan-demo", "ph-demo", "pack-demo", "digest-demo", "tiers-demo", "subs-demo", "metrics-demo", "once", "serve"):
        ap.add_argument(f"--{f}", dest=f.replace("-", "_"), action="store_true", help=f"run {f}")
    ap.add_argument("--offline", action="store_true", help="force offline fixture topics")
    ap.add_argument("--llm", action="store_true", help="upgrade to LLM mode if OPENROUTER key present")
    ap.add_argument("--limit", type=int, default=5, help="topics per source (live)")
    ap.add_argument("--port", type=int, default=8917, help="port for --serve self-test")
    args = ap.parse_args(argv)

    any_demo = any([args.scan_demo, args.ph_demo, args.pack_demo, args.digest_demo,
                    args.tiers_demo, args.subs_demo, args.metrics_demo, args.once, args.serve])
    if not any_demo:
        ap.print_help()
        return 2

    rc = 0
    top = None
    last_pack = None
    if args.scan_demo:
        top = demo_scan(args)
    if args.ph_demo:
        demo_ph(args)
    if args.pack_demo or args.digest_demo:
        if top is None:
            top, _ = scan_topics(args)
        last_pack = demo_pack(top, args)
        if args.digest_demo:
            demo_digest(last_pack, args)
    if args.tiers_demo:
        demo_tiers(args)
    if args.subs_demo:
        demo_subs(args)
    if args.metrics_demo:
        if top is None:
            top, _ = scan_topics(args)
        demo_metrics(top, args)
    if args.once:
        demo_once(args)
    if args.serve:
        rc = 0 if demo_serve(args) else 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
