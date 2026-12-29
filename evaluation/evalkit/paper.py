"""Writes reports/PAPER_METRICS.md. Every measured number is computed here from the raw files or read from the recomputed summaries."""
import csv, json, random, statistics as st
from math import comb, sqrt
from . import metrics as m
from .paths import REPORTS, RESULTS
EVAL = RESULTS.parent
def rd(p):
    with open(RESULTS/p, encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
def jl(p): return [json.loads(l) for l in open(RESULTS/p, encoding="utf-8") if l.strip()]
def wil(k, n, z=1.96):
    if not n: return None
    p=k/n; d=1+z*z/n; c=p+z*z/2/n; h=z*sqrt(p*(1-p)/n+z*z/4/n/n); return 100*(c-h)/d, 100*(c+h)/d
def ci(k, n): a,b = wil(k,n); return f"{k}/{n} ({100*k/n:.1f}%) | {a:.1f}–{b:.1f}"
def pc(k, n): return f"{k}/{n} ({100*k/n:.1f}%)"
def boot(x, n=20000):
    r=random.Random(1); b=sorted(st.median(r.choices(x,k=len(x))) for _ in range(n)); return b[int(.025*n)], b[int(.975*n)]
def tab(h, rs): return "\n".join(["| "+" | ".join(h)+" |","|"+"---|"*len(h)]+["| "+" | ".join(map(str,r))+" |" for r in rs])
s1 = lambda v: "–" if v in (None,"") else f"{float(v)/1000:.2f}"
COR = lambda r: r["correctness"]=="Correct"
def sheets(name): return [{r["item_id"]: r for r in rd(f"T2/{name}_scorer_{n}.csv")} for n in (1,2)]
def mcnemar(b, c): n=b+c; return 1.0 if not n else min(1.0, 2*sum(comb(n,i) for i in range(min(b,c)+1))/2**n)
def disagreements():
    """One sheet with the answers the scorers rated differently and an empty final_rating column. Never overwritten once it exists."""
    p=RESULTS/"T2/t2_disagreements.csv"
    if p.exists(): return
    out=[]
    for name in ("t2","t2_rag_vs_search"):
        a,b=sheets(name)
        out+=[{"item":q,"question":a[q]["question"],"expected_answer":a[q]["expected_answer"],"answer":a[q]["answer"],"scorer_1":a[q]["correctness"],"scorer_2":b[q]["correctness"],"final_rating":""} for q in a if a[q]["correctness"]!=b[q]["correctness"]]
    with open(p,"w",encoding="utf-8-sig",newline="") as f: w=csv.DictWriter(f,out[0].keys()); w.writeheader(); w.writerows(out)
def final():
    """Final ratings (agreed ones plus the settled ones), or None until every disagreement is settled."""
    p=RESULTS/"T2/t2_disagreements.csv"
    if not p.exists(): return None
    d={r["item"]:r["final_rating"].strip() for r in rd("T2/t2_disagreements.csv")}
    if not all(v in ("Correct","Partly correct","Wrong") for v in d.values()): return None
    return [{q:d.get(q,a[q]["correctness"]) for q in a} for a,_ in (sheets("t2"),sheets("t2_rag_vs_search"))]
def sections():
    O = {}
    # T1
    R = jl("T1/t1_latency_raw.jsonl"); ok=[r for r in R if r["status"]=="success"]; e=[r["e2e_t0_t5_ms"] for r in ok]; lo,hi=boot(e)
    N = {"asr_ms":"Speech recognition (Scribe)","classifier_ms":"Classifier","scene_ms":"Scene description","gemini_ms":"Answer model","summarize_ms":"Summarizer (hands-free only)","tts_to_playback_ms":"TTS request to playback start","playback_ms":"Audio playback","e2e_t0_t5_ms":"**End to end, t0 to t5**","total_t0_t6_ms":"Whole interaction, t0 to t6"}
    stg = [(N[r["stage"]],r["n"],s1(r["median_ms"]),s1(r["p90_ms"]),s1(r["max_ms"])) for r in rd("T1/t1_stage_summary.csv") if r["stage"] in N]
    G=[]
    for f,c,lab in (("input_mode","input_mode",{"handsfree":"Hands-free","touch":"Touch path"}),("language","input_language",{"en":"English","hi":"Hindi","ta":"Tamil"}),("question_type","question_type",{"general":"General","campus":"Campus","handbook":"Handbook"})):
        G += [(lab[r[c]],r["trials"],r["n"],s1(r["median_ms"]),s1(r["p90_ms"]),s1(r["max_ms"])) for r in rd(f"T1/t1_{f}_summary.csv") if r["stage"]=="e2e_t0_t5_ms"]
    A = rd("T1/t1_scene_ablation.csv"); d=[float(r["diff_e2e_ms"]) for r in A]; dl,dh=boot(d); k=len(d); o=sorted(d,key=abs)
    W=sum(i+1 for i,x in enumerate(o) if x<0); T=k*(k+1)//2; W=min(W,T-W); pw=min(1,2*sum(sum(i+1 for i in range(k) if q>>i&1)<=W for q in range(2**k))/2**k)
    md=lambda f: s1(st.median(float(r[f]) for r in A))
    O["T1"]=f"""{tab(["Stage","n","Median (s)","P90 (s)","Max (s)"],stg)}

{len(R)} trials attempted, {len(ok)} answered, {len(R)-len(ok)} failed. Bootstrap 95% interval for the end-to-end median: {lo/1000:.2f}–{hi/1000:.2f} s. Latency covers answered trials only.

### End-to-end latency by group

{tab(["Group","Attempted","Answered","Median (s)","P90 (s)","Max (s)"],G)}

### Scene description on versus off

{tab(["Measure, {} pairs".format(k),"Scene on","Scene off"],[("Median end to end (s)",md("e2e_t0_t5_ms_on"),md("e2e_t0_t5_ms_off")),("Median answer model (s)",md("gemini_ms_on"),md("gemini_ms_off")),("Median whole interaction (s)",md("total_t0_t6_ms_on"),md("total_t0_t6_ms_off"))])}

Median paired difference: **{st.median(d)/1000:+.2f} s** (bootstrap 95% interval {dl/1000:.2f} to {dh/1000:.2f} s). The scene step was slower in {sum(x>0 for x in d)} of {k} pairs. Exact two-sided Wilcoxon signed-rank p = {pw:.3f}."""
    # T2
    a,b = sheets("t2"); raw={r["question_id"]:r for r in jl("T2/t2_answers_raw.jsonl")}; fail={q for q,r in raw.items() if r["status"]!="success"}; rows=[]; strict=[]
    for c,l in (("general","General knowledge"),("campus","Campus and handbook"),("memory","Follow-up (memory)"),("visual","Camera"),(None,"**Overall**")):
        K=[q for q in a if c in (None,a[q]["category"])]; n=len(K); J=[q for q in K if q not in fail]
        x=[[sum(s[q]["correctness"]==v for q in K) for v in ("Correct","Partly correct","Wrong")] for s in (a,b)]
        both=sum(COR(a[q]) and COR(b[q]) for q in K); rows.append((l,n,n-len(J),*[" / ".join(map(str,y)) for y in x])); strict.append((l,*ci(both,n).split(" | "),pc(sum(COR(a[q]) or COR(b[q]) for q in K),n),pc(sum(COR(a[q]) and COR(b[q]) for q in J),len(J))))
    I=json.loads((RESULTS/"T2/t2_inter_rater_agreement.json").read_text()); ka=lambda n,f: "undefined" if I[n][f]["cohens_kappa"] is None else f"{I[n][f]['cohens_kappa']:.2f}"
    ag=[(l,I[n]["n"],f"{100*I[n][f]['observed_agreement']:.1f}%",ka(n,f)) for l,n,f in (("Correctness, main test","t2","correctness"),("Too long, main test","t2","too_long"),("Correctness, handbook vs web","t2_rag_vs_search","correctness"),("Too long, handbook vs web","t2_rag_vs_search","too_long"))]
    sp=[sum(s[q]["spoken_changes_meaning"]=="Yes" for q in s) for s in (a,b)]; tl=[sum(s[q]["too_long"]=="Yes" for q in s) for s in (a,b)]
    p,q2=sheets("t2_rag_vs_search"); key=json.loads((EVAL/"scoring/rag_vs_search_blinding_key.json").read_text()); rb={r["trial_id"]:r for r in jl("T2/t2_rag_vs_search_raw.jsonl")}; M={}; rv=[]
    for x,t in key.items(): _,qid,me=t.split("-"); M.setdefault(me,{})[qid]=x
    t2b={r["method"]:r for r in rd("T2/t2_rag_vs_search_summary.csv")}
    for me,l,rk in (("rag","Handbook retrieval","Handbook retrieval"),("search","Web search","Web search")):
        X=M[me]; val=[c for c in X if rb[f"T2B-{c}-{me}"]["status"]=="success"]; cnt=lambda s: " / ".join(str(sum(s[X[c]]["correctness"]==v for c in X)) for v in ("Correct","Partly correct","Wrong"))
        rv.append((l,len(X),len(X)-len(val),cnt(p),cnt(q2),pc(sum(COR(p[X[c]]) and COR(q2[X[c]]) for c in X),len(X)),pc(sum(COR(p[X[c]]) and COR(q2[X[c]]) for c in val),len(val)),s1(t2b[rk]["median_ms"]),s1(t2b[rk]["max_ms"])))
    bo=lambda me,c: COR(p[M[me][c]]) and COR(q2[M[me][c]]); ro=sum(bo("rag",c) and not bo("search",c) for c in M["rag"]); so=sum(bo("search",c) and not bo("rag",c) for c in M["rag"])
    fin=final(); note="The scorers haven't settled their disagreements, so there is no agreed final score. Report the first and third result columns as the lower and upper bounds."
    if fin:
        cs=[(l,[q for q in a if c in (None,a[q]["category"])]) for c,l in (("general","General knowledge"),("campus","Campus and handbook"),("memory","Follow-up (memory)"),("visual","Camera"),(None,"**Overall**"))]
        v=lambda K,D: " / ".join(str(sum(D[q]==x for q in K)) for x in ("Correct","Partly correct","Wrong"))
        note="Final scores after the scorers settled their disagreements:\n\n"+tab(["Group","Correct / partly / wrong","Correct","95% interval"],[(l,v(K,fin[0]),*ci(sum(fin[0][q]=="Correct" for q in K),len(K)).split(" | ")) for l,K in cs]+[(l,v(M[me].values(),fin[1]),*ci(sum(fin[1][x]=="Correct" for x in M[me].values()),len(M[me])).split(" | ")) for l,me in (("Handbook retrieval","rag"),("Web search","search"))])
    O["T2"]=f"""{tab(["Category","Questions","No answer","Scorer 1: correct / partly / wrong","Scorer 2: correct / partly / wrong"],rows)}

Questions with no answer were scored Wrong and stay in every denominator unless stated. EVA had searched the web for {sum(bool(r.get("search_grounding_used")) for r in raw.values() if r["status"]=="success")} of the {len(raw)-len(fail)} questions it answered.

### Correctness using both scorers

{tab(["Category","Both said Correct","95% interval","At least one said Correct","Both said Correct, answered only"],strict)}

{note}

### Agreement between scorers

{tab(["Rating","Answers","Raw agreement","Cohen's kappa"],ag)}

Kappa for "too long" isn't informative: Scorer 1 marked {tl[0]} of {len(a)} main-test answers too long and Scorer 2 marked {tl[1]}. Kappa is undefined for the second set because every rating was "No".

The scorers also judged whether the shortened spoken version changed the meaning. Scorer 1 said yes for {sp[0]} answers and Scorer 2 for {sp[1]}, so this measure is not reliable.

### Handbook retrieval versus web search

{tab(["Method","Questions","Failed","Scorer 1: correct / partly / wrong","Scorer 2: correct / partly / wrong","Both said Correct","Both said Correct, valid only","Median (s)","Max (s)"],rv)}

Paired by question, {ro} were correct only with the handbook and {so} only with web search (exact McNemar p = {mcnemar(ro,so):.2f}). **This doesn't show that either method is more accurate.** Time covers finding evidence and writing the answer, on valid answers only."""
    # T3
    L=rd("T3/t3_language_matrix.csv"); A3=rd("T3/t3_asr_metrics.csv"); an=sum(int(r["answered"]) for r in L); at=sum(int(r["attempted"]) for r in L); lg=sum(int(r["reply_in_chosen_language"]) for r in L)
    O["T3"]=f"""{tab(["Spoken","Reply","Attempted","Answered","Reply in chosen language","Median end to end (s)"],[(r["spoken"],r["reply"],r["attempted"],r["answered"],r["reply_in_chosen_language"],s1(r["median_ms"])) for r in L])}

Answered: {ci(an,at).replace(" | ",", 95% interval ")}. Reply in the chosen language: {ci(lg,an).replace(" | ",", 95% interval ")} of answered trials. All {at-an} failures were web results too long for the substitute answer model.

### Speech recognition

{tab(["Spoken","Transcripts","WER (%)","CER (%)"],[(r["spoken"],r["attempted"],r["WER_pct"],r["CER_pct"]) for r in A3])}

Each language has 5 recordings, each used for three reply languages."""
    # T4
    H=[r for r in rd("T4/t4_summary.csv") if r["audio_source"]=="human"]; F=[r for r in rd("T4/t4_wake_word_comparison.csv") if r["hours_monitored"]]; wn={"assistant":"assistant (deployed)","eva":"Eva"}; cn={"normal":"Quiet","noise":"Noise"}
    tot=[(wn[w],"Both",*ci(sum(int(r["detected"]) for r in H if r["wake_word"]==w),sum(int(r["trials"]) for r in H if r["wake_word"]==w)).split(" | "),"","","") for w in wn]
    sl={(r["wake_word"],r["condition"]):r for r in rd("T4/t4_human_by_speaker.csv") if r["speaker"]=="all"}; X=lambda r,k: s1(sl[r["wake_word"],r["condition"]][f"latency_from_speech_end_{k}_ms"])
    det=[(wn[r["wake_word"]],cn[r["condition"]],*ci(int(r["detected"]),int(r["trials"])).split(" | "),X(r,"median"),X(r,"p90"),X(r,"max")) for r in sorted(H,key=lambda r:(r["wake_word"],r["condition"]!="normal"))]
    O["T4"]=f"""{tab(["Wake word","Condition","Detected","95% interval (%)","Median activation (s)","P90 (s)","Max (s)"],det+[tuple(x or "–" for x in t) for t in tot])}

### False activations

{tab(["Wake word","Hours monitored","False activations","Per hour","95% upper bound per hour"],[(wn[r["wake_word"]],r["hours_monitored"],r["false_activations"],r["per_hour"],r["upper95_per_hour"]) for r in F])}"""
    # T6
    s=rd("T6/t6_action_summary.csv")[0]; i=lambda k:int(s[k]); D=[r for r in rd("T6/t6_rules_text_diagnostic_summary.csv") if r["group"]=="all"][0]
    lt=m.summary([r.get("speech_to_arm_publish_ms") for r in jl("T6/t6_actions_raw.jsonl") if r.get("expected_action") in ("hello","bye","handshake")])
    O["T6"]=f"""{tab(["Measure, spoken commands","Result","95% interval (%)"],[("Correct action chosen",*ci(i("correct_action"),i("commands")).split(" | ")),("Correct `arm_state` message",*ci(i("arm_correct"),i("arm_expected")).split(" | ")),("Message on `/place`",*ci(i("place_messages"),i("place_expected")).split(" | ")),("Confusing sentences that wrongly triggered",*ci(i("false_triggers"),i("confusing_negatives")).split(" | "))])}

End of speech to `arm_state`: median {s1(s["speech_to_arm_median_ms"])} s, P90 {s1(lt["p90_ms"])} s, maximum {s1(s["speech_to_arm_max_ms"])} s (n = {s["speech_to_arm_n"]}).

On 50 typed sentences, which test the rules alone, {pc(int(D["expected_action_detected"]),int(D["positives"]))} commands were detected and {pc(int(D["false_triggers"]),int(D["negatives"]))} confusing sentences triggered wrongly."""
    return O
def write():
    disagreements()
    O=sections(); T={"T1":"T1: response latency","T2":"T2: answer quality","T3":"T3: languages","T4":"T4: wake word","T6":"T6: speech to action"}
    t="# EVA HRI evaluation: metrics for the paper\n\nGenerated by `evalkit/paper.py` from the raw results. Limits and wording notes are in `FINAL_EVALUATION_REPORT.md`.\n\n**All answers came from substitute Groq models, not Gemini. T5 (face recognition) has not been measured.**\n"
    for k,h in T.items(): t+=f"\n## {h}\n\n{O[k]}\n"
    (REPORTS/"PAPER_METRICS.md").write_text(t,"utf-8"); return t
if __name__=="__main__": print(write())
