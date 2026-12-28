"""Summaries of the alternative-model, synthetic-speech runs, recomputed from raw logs. Never pooled with human or deployed-model data."""
import json, pathlib, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from evalkit import metrics as m
from evalkit.paths import REPORTS, RESULTS
from evalkit.store import write_csv
L = lambda f: [json.loads(x) for x in open(RESULTS/f)] if (RESULTS/f).exists() else []
def q(rs, k):
    v = [r[k] for r in rs if r.get(k) is not None]
    return {"n": len(v), "median_ms": round(st.median(v)), "p90_ms": round(PCT(v, 90)), "max_ms": round(max(v))} if v else {"n": 0}
def PCT(v, p):
    s = sorted(v); k = (len(s)-1)*p/100; i = int(k); return s[i]+(s[min(i+1, len(s)-1)]-s[i])*(k-i)      # linear interpolation, numpy default
STAGES = ["e2e_t0_t5_ms", "asr_ms", "classifier_ms", "scene_ms", "gemini_ms", "summarize_ms", "tts_first_chunk_ms", "total_t0_t6_ms"]
A = L("T1/t1_latency_synthetic_raw.jsonl"); rows = []
for f in (None, "input_mode", "input_language", "question_type"):
    for v in (["all"] if f is None else sorted({r[f] for r in A})):
        g = A if f is None else [r for r in A if r[f] == v]; rows += [{"group": f or "overall", "value": v, "stage": s, "attempted": len(g), "failed": sum(r["status"] != "success" for r in g), **q(g, s)} for s in STAGES]
write_csv(RESULTS/"T1"/"t1_synthetic_alternative_summary.csv", rows)
o = ["# Results with alternative models and synthetic speech\n", "**These are not measurements of EVA as deployed and not human-speech results.** Answer, classifier, summarizer and scene models are all substitutes; wake word, Scribe, Murf, prompts and code path are EVA's. The scene step saw one fixed photo. The laptop was under heavy load from other programs. Groq SDK retries were off. A trial stopped by a provider limit was repeated and is listed in `results/quota_log.jsonl`; Qwen refused scene requests it expected to exceed 1000 output tokens, so long scene descriptions are under-represented.\n",
     "## T1 latency (answers: Nemotron 3.5 Super VL with OpenRouter web search; scene: Qwen 3.8 27B)\n", "| Group | n | End of question to speech, median | P90 | Max |\n|---|---|---|---|---|"]
o += [f"| {r['value']} | {r['n']} | {r['median_ms']/1000:.1f} s | {r['p90_ms']/1000:.1f} s | {r['max_ms']/1000:.1f} s |" for r in rows if r["stage"] == "e2e_t0_t5_ms" and r["n"]]
o += ["\n| Stage (all trials) | n | Median ms | P90 | Max |\n|---|---|---|---|---|"]+[f"| {r['stage']} | {r['n']} | {r['median_ms']} | {r['p90_ms']} | {r['max_ms']} |" for r in rows if r["group"] == "overall" and r["n"]]
o += ["\n## T1-B scene on/off, paired\n"]
for f in ("t1_scene_ablation_synthetic_raw", "t1_scene_ablation_groq_synthetic_raw"):
    B = {r["trial_id"]: r for r in L(f"T1/{f}.jsonl")}; d = []
    for t in B:
        x, y = B[t], B.get(t[:-2]+"off") if t.endswith("-on") else None
        if y and x["e2e_t0_t5_ms"] and y["e2e_t0_t5_ms"]: d.append({"pair": t[:-3], "on_ms": x["e2e_t0_t5_ms"], "off_ms": y["e2e_t0_t5_ms"], "difference_ms": round(x["e2e_t0_t5_ms"]-y["e2e_t0_t5_ms"], 1), "scene_ms": x["scene_ms"]})
    if d: write_csv(RESULTS/"T1"/f"{f.replace('_raw','_pairs')}.csv", d); o.append(f"`{f}`: {len(d)} complete pairs of 10; differences {', '.join(str(round(x['difference_ms'])) for x in d)} ms."+(" Too few for a conclusion." if len(d) < 6 else f" Median {round(st.median([x['difference_ms'] for x in d]))} ms."))
C = L("T3/t3_multilingual_synthetic_raw.jsonl"); o += [f"\n## T3 languages\n\n{len(C)} of 45 trials. Reply language needs human review: the automatic detector counts letters, so Hindi text with English names can be labelled English."]
T = L("T6/t6_actions_synthetic_raw.jsonl"); p = [r for r in T if r["polarity"] == "positive"]; n = [r for r in T if r["polarity"] == "negative"]
o += [f"\n## T6 actions from synthetic speech\n\nExpected action detected in {sum(r['expected_action_present'] for r in p)} of {len(p)} commands ({sum(r['correct_action'] for r in p)} with no extra action). False triggers in {sum(r['false_activation'] for r in n)} of {len(n)} deliberately confusing negatives. `/place` messages: {sum(r['place_topic_messages'] or 0 for r in T)}."]
s = q(T, "speech_to_arm_publish_ms"); o += [f"End of speech to `arm_state`: median {s['median_ms']} ms, maximum {s['max_ms']} ms (n={s['n']})."] if s["n"] else []
D = L("T2/t2_answers_raw.jsonl"); F = L("T2/t2_answers_flashlite_partial_raw.jsonl")
o += [f"\n## T2 answers\n\n{len(D)} of 60 attempted with gpt-oss-120b and Groq browser search: {sum(r['status']=='success' for r in D)} answered, {sum(r['status']!='success' for r in D)} failed ({', '.join(r['trial_id'] for r in D if r['status']!='success')}). The failures are `context_length_exceeded`: Groq's search returned more text than the model accepts. They belong to the substitute setup, not to EVA's Gemini setup, and stay in the denominator. Also {len(F)} from the abandoned Flash-Lite run, kept separately. Not scored by people yet."]
r = json.loads((RESULTS/"T2"/"t2b_retrieval_check.json").read_text()); o += [f"\n## T2-B retrieval check\n\nEvidence passage in the top 3 for {r['evidence_in_top3']} of {r['questions']} questions (in the index for {r['evidence_in_index']}). Uses int8 bge-large."]
(REPORTS/"ALTERNATIVE_SETUP_RESULTS.md").write_text("\n".join(o)+"\n"); print("\n".join(o))
