"""Scoring pages for the two human scorers.
  scoring_kit.py build              -> scoring_kit/EVA_Scoring_Scorer_1.html and _2.html
  scoring_kit.py import FILE...     -> writes the returned scores into results/T2/*_scorer_N.csv, then run: run_evaluation.py t2-import"""
import csv, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; T2 = ROOT/"results"/"T2"; KIT = ROOT/"scoring_kit"
SHEETS = ("t2", "t2_rag_vs_search"); RATE = {"correctness": ("Correct","Partly correct","Wrong"), "too_long": ("Yes","No")}
def read(name, n):
    with open(T2/f"{name}_scorer_{n}.csv", encoding="utf-8-sig", newline="") as f: r = csv.DictReader(f); return r.fieldnames, list(r)
def items(n):
    out = []
    for s in SHEETS:
        for r in read(s, n)[1]:
            ctx = "\n".join(f"Person: {c['user']}\nEVA: {c['assistant']}" for c in json.loads(r.get("context_transcript") or "[]"))
            out.append({"key": f"{s}:{r['item_id']}", "q": r["question"], "e": r["expected_answer"], "a": r["answer"], "ctx": ctx, "s": r.get("spoken_version") or ""})
    return out
kit = lambda it: hashlib.sha256(json.dumps(sorted((x["key"], x["a"]) for x in it), ensure_ascii=False).encode()).hexdigest()[:10]
def page(n, test=""):
    it = items(n); d = json.dumps(it, ensure_ascii=False).replace("<", "\\u003c")
    return (KIT/"template.html").read_text("utf-8").replace("__N__", str(n)).replace("__KIT__", kit(it)).replace("/*TEST*/", test).replace("__ITEMS__", d)
def load(path):
    d = json.loads(pathlib.Path(path).read_text("utf-8")); n = d.get("scorer")
    if d.get("kind")!="eva-scores" or n not in (1,2): raise SystemExit(f"{path}: not an EVA score file")
    it = items(n)
    if d["kit"]!=kit(it): raise SystemExit(f"{path}: made from different answers than the current sheets; nothing imported")
    bad = [x["key"] for x in it if any(d["scores"].get(x["key"], {}).get(f) not in v for f,v in RATE.items())]
    if bad or set(d["scores"])-{x["key"] for x in it}: raise SystemExit(f"{path}: incomplete or unknown items: {bad[:5]}")
    return n, d["scores"]
def store(n, sc):
    for s in SHEETS:
        cols, rs = read(s, n)
        if any(r["correctness"] and r["correctness"]!=sc[f"{s}:{r['item_id']}"]["correctness"] for r in rs): raise SystemExit(f"{s}_scorer_{n}.csv already holds different ratings; not overwritten")
        for r in rs:
            for f in ("correctness","too_long","spoken_changes_meaning","notes"):
                if f in cols: r[f] = sc[f"{s}:{r['item_id']}"].get(f, "")
        with open(T2/f"{s}_scorer_{n}.csv", "w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rs)
    print(f"scorer {n}: {len(sc)} scores imported")
if __name__=="__main__":
    if sys.argv[1:2]==["build"]:
        for n in (1,2): p = KIT/f"EVA_Scoring_Scorer_{n}.html"; p.write_text(page(n), "utf-8"); print(p, len(items(n)), "answers")
    elif sys.argv[1:2]==["import"] and sys.argv[2:]:
        got = [load(p) for p in sys.argv[2:]]
        if len({n for n,_ in got})!=len(got): raise SystemExit("two files from the same scorer")
        for g in got: store(*g)
    else: raise SystemExit(__doc__)
