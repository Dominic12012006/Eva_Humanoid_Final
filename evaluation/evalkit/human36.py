"""T3 and T6 results on real voices, recomputed from the raw rows. Used by writeup.py; also writes the CSV files."""
from . import metrics as m
from .paths import RESULTS
from .report import rows
import csv, json, statistics as st
N = {"en": "English", "hi": "Hindi", "ta": "Tamil"}
pct = lambda a, b: round(100*a/b, 1) if b else None
med = lambda v: round(st.median(v)) if v else None
def save(path, rs):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(rs[0])); w.writeheader(); w.writerows(rs)
def t3():
    T = rows("T3", "t3_multilingual_raw")
    if not T: return None
    def g(rs, **k):
        ok = [r for r in rs if r["status"]=="success"]; heard = [r for r in rs if r["asr_transcript"] is not None]
        return {**k, "attempted": len(rs), "answered": len(ok), "reply_in_chosen_language": sum(r["reply_language_match"] is True for r in ok),
                "WER_pct": pct(sum(r["word_edits"] for r in heard), sum(r["ref_words"] for r in heard)), "CER_pct": pct(sum(r["char_edits"] for r in heard), sum(r["ref_chars"] for r in heard)),
                "median_ms": med([r["e2e_t0_t5_ms"] for r in ok if r["e2e_t0_t5_ms"] is not None])}
    grid = [g([r for r in T if (r["input_language"], r["selected_output_language"])==(a, b)], spoken=N[a], reply=N[b]) for a in N for b in N]
    by = [g([r for r in T if r["input_language"]==a], spoken=N[a]) for a in N]
    save(RESULTS/"T3"/"t3_language_matrix.csv", grid)
    save(RESULTS/"T3"/"t3_asr_metrics.csv", [{k: v for k, v in r.items() if k in ("spoken","attempted","WER_pct","CER_pct")} for r in by])
    bad = {(r["trial_id"], r["run_id"]) for r in T if r["status"]!="success"}      # the row only has the generic HTTP 500; the cause is in the events
    ev = [json.loads(l) for l in open(RESULTS/"T3"/"events.jsonl", encoding="utf-8")]
    ctx = len({e["trial_id"] for e in ev if e["event"]=="gemini_error" and (e["trial_id"], e["run_id"]) in bad and "context_length_exceeded" in str(e.get("error"))})
    return T, grid, by, ctx
def t6():
    T = rows("T6", "t6_actions_raw")
    if not T: return None
    P, Q = [[r for r in T if r["polarity"]==x and r["status"]=="success"] for x in ("positive", "negative")]
    lat = [r["speech_to_arm_publish_ms"] for r in P if r["speech_to_arm_publish_ms"] is not None]
    arm = [r for r in P if not r["expected_action"].startswith("place")]
    s = {"trials": len(T), "commands": len(P), "correct_action": sum(r["expected_action"]==r["actual_action"] for r in P), "confusing_negatives": len(Q), "false_triggers": sum(bool(r["false_activation"]) for r in Q),
         "arm_expected": len(arm), "arm_correct": sum(r["arm_payload"]==r["expected_action"] for r in arm), "place_expected": len(P)-len(arm), "place_messages": sum(r["place_topic_messages"] or 0 for r in T),
         "speech_to_arm_n": len(lat), "speech_to_arm_median_ms": med(lat), "speech_to_arm_max_ms": round(max(lat)) if lat else None}
    save(RESULTS/"T6"/"t6_action_summary.csv", [s]); return T, s
def t2b():
    T = rows("T2", "t2_rag_vs_search_raw")
    if not T: return None
    out = []
    for a, n in (("rag", "Handbook retrieval"), ("search", "Web search")):
        r = [x for x in T if x["arm"]==a]; ok = [x for x in r if x["status"]=="success"]
        out.append({"method": n, "questions": len(r), "valid_answers": len(ok), "result_too_long_for_model": sum("context_length_exceeded" in (x["error_message"] or "") for x in r),
                    "did_not_search": sum(x["error_type"]=="isolation_not_met" for x in r), "median_ms": med([x["latency_ms"] for x in ok]), "max_ms": round(max(x["latency_ms"] for x in ok))})
    save(RESULTS/"T2"/"t2_rag_vs_search_summary.csv", out); return out
