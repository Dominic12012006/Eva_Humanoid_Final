"""Recomputes every summary from raw JSONL, validates, writes status, reports and the bundle."""
import json, re, zipfile
from collections import Counter
from . import metrics as m
from .common import dataset
from .loader import load_env
from .paths import REPORTS, RESULTS, ROOT
from .store import Store, write_csv
STAGES=["asr_ms","classifier_ms","scene_ms","gemini_ms","summarize_ms","tts_first_chunk_ms","tts_to_playback_ms","playback_ms","e2e_t0_t5_ms","total_t0_t6_ms"]
rows=lambda e,n: Store(e,n).rows()
def rate(k,n):
    lo,hi=m.wilson(k,n); return {"k":k,"n":n,"rate_pct":None if not n else round(100*k/n,1),"ci95_low":None if lo is None else round(100*lo,1),"ci95_high":None if hi is None else round(100*hi,1)}
def group(rs,key):
    g={}
    for r in rs: g.setdefault(key(r),[]).append(r)
    return sorted(g.items(),key=lambda x:str(x[0]))
def lat(rs,name,key):
    out=[]
    for k,g in group(rs,key):
        for s in STAGES: out.append({name:k,"stage":s,"trials":len(g),"failed":sum(r["status"]!="success" for r in g),**m.summary([r.get(s) for r in g if r["status"]=="success"])})
    return out
def summarise():
    S={}
    a=rows("T1","t1_latency_raw"); d=RESULTS/"T1"
    if a:
        for f,n,k in (("t1_stage_summary","population",lambda r:"all"),("t1_language_summary","input_language",lambda r:r["input_language"]),("t1_question_type_summary","question_type",lambda r:r["question_type"]),("t1_input_mode_summary","input_mode",lambda r:r["input_mode"])): write_csv(d/f"{f}.csv",lat(a,n,k))
        S["T1"]=lat(a,"population",lambda r:"all")
    b={r["trial_id"]:r for r in rows("T1","t1_scene_ablation_groq_raw")}
    if b:
        P=[(b[f"T1B-P{i:02}-on"],b[f"T1B-P{i:02}-off"]) for i in range(1,21) if f"T1B-P{i:02}-on" in b and f"T1B-P{i:02}-off" in b]; P=[p for p in P if all(x["status"]=="success" for x in p)]
        write_csv(d/"t1_scene_ablation.csv",[{"pair_id":x["pair_id"],**{f"{s}_{n}":r.get(s) for s in STAGES for n,r in(("on",x),("off",y))},"diff_e2e_ms":round(x["e2e_t0_t5_ms"]-y["e2e_t0_t5_ms"],1)} for x,y in P])
        S["T1B"]={"pairs":len(P),"paired_diff_on_minus_off":m.summary([x["e2e_t0_t5_ms"]-y["e2e_t0_t5_ms"] for x,y in P])}
    t=rows("T3","t3_multilingual_raw")
    if t:
        mx=[]
        for (i,o),g in group(t,lambda r:(r["input_language"],r["selected_output_language"])): ok=[r for r in g if r["status"]=="success"]; mx.append({"input":i,"output":o,"trials":len(g),"failed":len(g)-len(ok),**{f"text_reply_{k}":v for k,v in rate(sum(bool(r["reply_language_match"]) for r in ok),len(ok)).items()}})
        write_csv(RESULTS/"T3"/"t3_language_matrix.csv",mx)
        write_csv(RESULTS/"T3"/"t3_asr_metrics.csv",[asr(g,{"input":k[0],"asr_language_code":k[1]}) for k,g in group(t,lambda r:(r["input_language"],r["asr_language_code"]))]); S["T3"]=mx
        for f,c in (("t3_language_review",["spoken_language_heard","text_language_correct","transcript_usable","notes"]),("t3_answer_review",["correctness","notes"])):
            p=RESULTS/"T3"/f"{f}.csv"
            if not p.exists(): write_csv(p,[{"trial_id":r["trial_id"],"selected_output_language":r["selected_output_language"],"reference_transcript":r["reference_transcript"],"asr_transcript":r["asr_transcript"],"expected_answer":r["expected_answer"],"generated_answer":r["generated_answer"],**{x:"" for x in c}} for r in t])
    s=rows("T3","t3_asr_synthetic_diagnostic_raw")
    if s: S["T3_synth"]=[asr(g,{"input":k[0],"asr_language_code":k[1]}) for k,g in group(s,lambda r:(r["input_language"],r["asr_language_code"]))]; write_csv(RESULTS/"T3"/"t3_asr_synthetic_diagnostic_summary.csv",S["T3_synth"])
    w=rows("T4","t4_wake_word_raw"); n=rows("T4","t4_negative_monitoring")
    if w:
        out=[]
        for k,g in group(w,lambda r:(r["audio_source"],r["configured_wake_word"],r["acoustic_condition"])):
            v=[r for r in g if r["status"]=="success"]; q=rate(sum(r["actual_activation"] for r in v),len(v)); out.append({"audio_source":k[0],"wake_word":k[1],"condition":k[2],"trials":len(g),"service_failures":len(g)-len(v),"speakers":len({r["speaker"] for r in g}),"detected":q["k"],"detection_pct":q["rate_pct"],"ci95_low":q["ci95_low"],"ci95_high":q["ci95_high"],"miss_pct":None if not v else round(100-q["rate_pct"],1),"miss_reasons":dict(Counter(r["miss_reason"] for r in v if r["miss_reason"])),**m.summary([r["activation_latency_ms"] for r in v],"activation_")})
        write_csv(RESULTS/"T4"/"t4_summary.csv",out); S["T4"]=out
    if n:
        o=[]
        for k,g in group(n,lambda r:r["configured_wake_word"]): h=sum(r["active_monitoring_s"] for r in g)/3600; f=sum(r["false_activations"] for r in g); o.append({"wake_word":k,"hours_monitored":round(h,3),"false_activations":f,"per_hour":round(f/h,2),"upper95_per_hour":round(m.poisson_upper(f,h),2),"phrases_captured":sum(r["phrases_captured"] for r in g),"phrases_transcribed":sum(r["phrases_transcribed"] for r in g),"service_errors":sum(r["service_errors"] for r in g)})
        S["T4C"]=o
    if w or n: write_csv(RESULTS/"T4"/"t4_wake_word_comparison.csv",S.get("T4",[])+[{"audio_source":"negative corpus",**x} for x in S.get("T4C",[])])
    f=rows("T5","t5_face_recognition_raw")
    if f:
        def fm(g,**x):
            e=[r for r in g if r["enrolled"]]; u=[r for r in g if not r["enrolled"]]; c=lambda q,k:sum(bool(r[k]) for r in q)
            return {**x,"frames":len(g),"enrolled_frames":len(e),"non_enrolled_frames":len(u),"correct_id_pct":rate(c(e,"correct_identification"),len(e))["rate_pct"],"wrong_id_pct":rate(c(e,"wrong_identification"),len(e))["rate_pct"],"false_rejection_pct":rate(c(e,"false_rejection"),len(e))["rate_pct"],"false_acceptance_pct":rate(c(u,"false_acceptance"),len(u))["rate_pct"],"detection_failure_pct":rate(sum(not r["face_detected"] for r in g),len(g))["rate_pct"],**m.summary([r["processing_ms"] for r in g])}
        for k,nm in (("lighting","lighting"),("angle_deg","angle"),("distance_m","distance")): write_csv(RESULTS/"T5"/f"t5_{nm}_summary.csv",[fm(g,**{k:v}) for v,g in group(f,lambda r:r[k])])
        write_csv(RESULTS/"T5"/"t5_confusion_matrix.csv",[{"expected":k,**Counter(r["predicted_identity"] or "NoFace" for r in g)} for k,g in group(f,lambda r:r["participant"])]); S["T5"]=fm(f)
    for nm,key in (("t6_rules_text_diagnostic_raw","T6_rules"),("t6_actions_raw","T6")):
        x=rows("T6",nm)
        if x: S[key]=t6(x); write_csv(RESULTS/"T6"/("t6_action_summary.csv" if key=="T6" else "t6_rules_text_diagnostic_summary.csv"),S[key])
    ev=RESULTS/"T6"/"events.jsonl"
    if ev.exists(): write_csv(RESULTS/"T6"/"t6_ros_events.csv",[e for e in map(json.loads,ev.read_text("utf-8").splitlines()) if e["event"].startswith("ros_")])
    for p in RESULTS.glob("T*/*_raw.jsonl"): Store(p.parent.name,p.stem).export_csv()
    if n: Store("T4","t4_negative_monitoring").export_csv()
    (RESULTS/"validation").mkdir(exist_ok=True); (RESULTS/"validation"/"summary.json").write_text(json.dumps(S,indent=1,ensure_ascii=False)); return S
def asr(g,k):
    ok=[r for r in g if r.get("asr_transcript")]; f=lambda a,b:None if not ok else round(100*sum(r[a] for r in ok)/sum(r[b] for r in ok),1)
    return {**k,"n":len(g),"no_transcript":len(g)-len(ok),"wer_pct":f("word_edits","ref_words"),"cer_pct":f("char_edits","ref_chars"),"exact_match":sum(r["word_edits"]==0 for r in ok)}
def t6(x):
    out=[]
    for k,g in [("all",x)]+group([r for r in x if r["expected_action"]!="none"],lambda r:r["expected_action"]):
        p=[r for r in g if r["polarity"]=="positive"]; n=[r for r in g if r["polarity"]=="negative"]; pl=[r for r in p if r["expected_action"].startswith("place")]; ar=[r for r in p if r not in pl]
        out.append({"group":k,"positives":len(p),"expected_action_detected":sum(r["expected_action_present"] for r in p),"exact_action_only":sum(r["correct_action"] for r in p),"negatives":len(n),"false_triggers":sum(r["false_activation"] for r in n),"arm_expected":len(ar),"arm_message_correct":sum(bool(r["correct_message"]) for r in ar),"place_expected":len(pl),"place_topic_published":sum(r["place_topic_messages"]>0 for r in pl)})
    return out
EXPECTED_MODEL={"eva-alt-gptoss120b-flashlite-v1":"gemini-2.5-flash-lite","eva-alt-gptoss120b-nemotron-qwenscene-v1":"nemotron-3.5-super-vl","eva-alt-gptoss120b-only-qwenscene-v1":"gpt-oss-120b"}
EXPECT={"T1-A synthetic, alternative models":("T1","t1_latency_synthetic_raw",20,False),"T1-B synthetic, alternative models":("T1","t1_scene_ablation_synthetic_raw",20,False),"T3 synthetic, alternative models":("T3","t3_multilingual_synthetic_raw",45,False),"T6 synthetic speech, alternative models":("T6","t6_actions_synthetic_raw",20,False),"T1-A":("T1","t1_latency_raw",100,True),"T1-B":("T1","t1_scene_ablation_groq_raw",40,True),"T2":("T2","t2_answers_raw",57,True),"T2-B":("T2","t2_rag_vs_search_raw",40,True),"T3":("T3","t3_multilingual_raw",135,True),
 "T4-A/B human":("T4","t4_wake_word_raw",160,True),"T4-A/B synthetic diagnostic":("T4","t4_wake_word_raw",160,False),"T4-C":("T4","t4_negative_monitoring",8,False),"T5":("T5","t5_face_recognition_raw",1080,True),"T6 speech":("T6","t6_actions_raw",50,True),"T6 rule diagnostic":("T6","t6_rules_text_diagnostic_raw",50,False),"T3 synthetic ASR diagnostic":("T3","t3_asr_synthetic_diagnostic_raw",90,False)}
def validate():
    """Independent audit of raw logs."""
    iss=[]; checks=0
    for p in sorted(RESULTS.glob("T*/*.jsonl")):
        if p.name=="events.jsonl": continue
        rs=[json.loads(l) for l in p.read_text("utf-8").splitlines()]; ids=[r["trial_id"] for r in rs]; checks+=len(rs)
        if len(ids)!=len(set(ids)): iss.append(f"{p.name}: duplicate trial ids")
        for r in rs:
            T=[r.get(f"t{i}") for i in range(7)]
            for i,j in ((0,1),(1,2),(3,4),(4,5),(5,6)):
                if T[i] is not None and T[j] is not None and T[i]>T[j]: iss.append(f"{r['trial_id']}: t{i}>t{j}")
            if 0 in T: iss.append(f"{r['trial_id']}: zero timestamp")
            if r.get("llm_model") and EXPECTED_MODEL.get(r["configuration_id"],"gemini-2.5-flash") not in r["llm_model"]: iss.append(f"{r['trial_id']}: model {r['llm_model']}")
            if r.get("scene_enabled") is False and r.get("scene_ms") is not None: iss.append(f"{r['trial_id']}: scene ran in off arm")
            if r.get("status")=="success" and r.get("error_type"): iss.append(f"{r['trial_id']}: success with error")
        c=p.with_suffix(".csv")
        if c.exists():
            from .store import read_csv
            if [x["trial_id"] for x in read_csv(c)]!=ids: iss.append(f"{p.name}: CSV and JSONL differ")
    from dotenv import dotenv_values; from .paths import REPO; keys=[x.strip() for x in dotenv_values(REPO/".env").values() if x and len(x.strip())>20]
    for p in list(RESULTS.rglob("*"))+list(REPORTS.rglob("*")):
        if p.is_file() and p.stat().st_size<50e6 and any(k.encode() in p.read_bytes() for k in keys): iss.append(f"CREDENTIAL in {p.name}")
    r={"rows_checked":checks,"issues":iss,"passed":not iss}; (RESULTS/"validation"/"validation.json").write_text(json.dumps(r,indent=1)); return r
def status(blockers):
    v=validate(); S={}
    for k,(e,n,exp,human) in EXPECT.items():
        r=rows(e,n)
        if k.startswith("T4-A/B"): r=[x for x in r if x["audio_source"]==("human" if "human" in k else "synthetic")]
        ok=sum(x["status"]=="success" for x in r); b=blockers.get(k,[])
        S[k]={"expected":exp,"attempted":len(r),"successful":ok,"failed":len(r)-ok,"pending":max(0,exp-len(r)),"status":"COMPLETE" if len(r)>=exp else "PARTIALLY_COMPLETE" if r else "BLOCKED" if b else "PENDING_HUMAN_INPUT","validation":None if not r else "PASSED" if v["passed"] else "ISSUES","human_participation_required":human,"blockers":b,"results":f"evaluation/results/{e}/{n}.csv" if r else None}
    S["Physical experiments"]={"status":"NOT_APPLICABLE","note":"Section 11 exclusions: they need the robot."}
    (RESULTS/"EXPERIMENT_STATUS.json").write_text(json.dumps(S,indent=1)); return S
def bundle():
    z=ROOT/"EVA_HRI_Evaluation_Results.zip"; skip={".venv",".cache","sandbox","private","recordings","__pycache__",".pytest_cache"}
    with zipfile.ZipFile(z,"w",zipfile.ZIP_DEFLATED) as f:
        for p in sorted(ROOT.rglob("*")):
            r=p.relative_to(ROOT)
            if p.is_file() and not skip&set(r.parts) and p.suffix not in(".zip",".wav",".jpg",".part"): f.write(p,"evaluation/"+str(r))
    return z
