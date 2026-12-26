"""Local JSONL event log + rolling report (no external DB, stdlib only).

Events: scan_done, pack_created, digest_built, digest_sent, sub_mint, sub_verify...
Report: counts per event inside a rolling window (default 7 days).
"""
import datetime
import json
import pathlib

from . import config


class Metrics:
    def __init__(self, path=None):
        self.path = pathlib.Path(path or (config.DATA_DIR / "events.jsonl"))
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, event, **kw):
        kw.update({"ts": int(datetime.datetime.now().timestamp()), "event": event})
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(kw, ensure_ascii=False) + "\n")

    def report(self, days=7):
        if not self.path.exists():
            return {"window_days": days, "events": {}, "total": 0}
        cutoff = datetime.datetime.now().timestamp() - days * 86400
        by, total = {}, 0
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if e.get("ts", 0) < cutoff:
                continue
            total += 1
            by[e["event"]] = by.get(e["event"], 0) + 1
        return {"window_days": days, "events": by, "total": total,
                "packs": by.get("pack_created", 0), "digests": by.get("digest_built", 0)}
