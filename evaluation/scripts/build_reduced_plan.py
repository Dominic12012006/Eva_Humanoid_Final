"""Smaller study chosen by the researcher on 2026-12-27. A balanced subset of the full plan, fixed before any of its trials ran."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from evalkit.common import dataset
from evalkit.paths import DATASETS
P = dataset("t1_plan.json"); cell = lambda t: (t["input_language"], t["question_type"])
cells = [(l, c) for l in ("en","hi","ta") for c in ("general","campus","handbook")]
def pick(mode, order, n):
    out, used = [], set()
    for k in range(n):
        c = order[k % 9]; t = next(t for t in P["trials"] if t["input_mode"] == mode and cell(t) == c and t["trial_id"] not in used); used.add(t["trial_id"]); out.append(t["trial_id"])
    return out
diag = [cells[i] for i in (0,4,8,1,5,6,2,3,7)]                      # any prefix stays balanced over languages and types
pairs, used = [], set()
for k in range(10):
    c = diag[k % 9]; p = next(p for p in P["ablation_pairs"] if cell(p) == c and p["pair_id"] not in used or (k == 9 and p["pair_id"] not in used)); used.add(p["pair_id"])
    pairs.append({"pair_id": p["pair_id"], "order": ["on","off"] if k % 2 == 0 else ["off","on"]})
o = {"t1_trials": pick("handsfree", diag, 12)+pick("touch", diag[3:]+diag[:3], 8), "t1_pairs": pairs, "t3_questions": ["S01","S06","S08","S11","S13"],
     "t6": ["A01","A04","A07","A09","A13","A17","A19","A21","A23","A25","A26","A30","A31","A32","A33","A34","A36","A40","A45","A46"]}
(DATASETS/"reduced_plan.json").write_text(json.dumps(o, indent=1)); print({k: len(v) for k, v in o.items()})
