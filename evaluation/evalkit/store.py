"""Append-only JSONL trial store: incremental, resumable, duplicate-safe."""
import csv, fcntl, json, os
from .paths import RESULTS

def _clean(v):
    return json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v

class Store:
    def __init__(self, experiment, name, base=None):
        self.dir = (base or RESULTS) / experiment
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / f"{name}.jsonl"
        self.csv = self.dir / f"{name}.csv"
    def rows(self):
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text("utf-8").splitlines() if l.strip()]
    def done(self, include_failed=True):
        return {r["trial_id"] for r in self.rows() if include_failed or r.get("status") == "success"} | deferred()
    def add(self, row):
        with open(self.path, "a+", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            if any(json.loads(l)["trial_id"] == row["trial_id"] for l in f if l.strip()):
                raise ValueError(f"duplicate trial_id {row['trial_id']}")
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush(); os.fsync(f.fileno())
    def export_csv(self):
        write_csv(self.csv, self.rows())

def write_csv(path, rows, fields=None):
    if fields is None:
        fields = []
        for r in rows:
            fields += [k for k in r if k not in fields]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _clean(r.get(k)) for k in fields})

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def deferred():
    """Trials stopped three times by provider limits since this batch began. They stay pending and are retried by the next batch."""
    import collections, os
    start, f = os.environ.get("EVA_BATCH_START"), RESULTS/"quota_log.jsonl"
    if not start or not f.exists(): return set()
    c = collections.Counter(r["trial_id"] for r in map(json.loads, f.read_text("utf-8").splitlines()) if r["utc"] >= start)
    return {k for k, n in c.items() if n >= 3}
