import json, pathlib, re, subprocess
from collections import Counter
R = pathlib.Path(__file__).resolve().parents[1]
L = lambda n: json.loads((R/"datasets"/n).read_text("utf-8"))
def squash(s): return re.sub(r"\s+", " ", s)
def pages():
    t = subprocess.check_output(["pdftotext","-layout",str(R.parent/"hand-book-2024-25.pdf"),"-"], text=True)
    return [squash(p) for p in t.split("\f")]
def test_quotes():
    p = pages()
    for q in L("t2_questions.json")["questions"] + L("t3_questions.json")["questions"]:
        if q["evidence_page"]: assert squash(q["evidence_quote"]) in p[q["evidence_page"]-1], q["question_id"]
def test_counts():
    c = Counter(q["category"] for q in L("t2_questions.json")["questions"]); assert c == dict(general=20, campus=20, visual=10, memory=10)
    t = L("t1_plan.json"); assert Counter(x["input_mode"] for x in t["trials"]) == {"handsfree":60,"touch":40}
    assert len({x["trial_id"] for x in t["trials"]}) == 100 and len(t["ablation_pairs"]) == 20
    for k in ("input_language","question_type"): assert set(Counter(x[k] for x in t["trials"]).values()) <= {33,34}, k
    assert len(L("t3_questions.json")["questions"])*9 == 135
    assert Counter(x["polarity"] for x in L("t6_action_questions.json")["utterances"]) == {"positive":30,"negative":20}
if __name__ == "__main__":
    test_counts(); test_quotes(); print("ok datasets")
