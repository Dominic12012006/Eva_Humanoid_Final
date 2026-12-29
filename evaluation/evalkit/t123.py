"""T1 latency, T2 answer quality, T3 multilingual, T6 primary: everything that needs the full AI pipeline."""
import json, os, re, time
from . import audio, loader, metrics as m, stimuli
from .common import dataset, meta, save_events, snapshot
from .paths import HANDBOOK, PRIVATE, REPO, RESULTS, SCORING
from .pipeline import LANG, HandsFree, Touch, build_row, net_probe, use_slot
from .store import Store, read_csv, write_csv
from .trace import TRACE

DEFAULT_SCENE = PRIVATE/"scenes"/"scene1.jpg"
REFERENCE_SCENE = PRIVATE/"reference_scene.jpg"       # fixed campus photo for questions that do not need vision
PACE_S = 25 if os.environ.get("EVA_ANSWER_BACKEND")=="groq" else 8                                            # free-tier requests per minute
def need_scene(p=None):
    p = p or REFERENCE_SCENE      # fixed for the whole study, so capturing webcam scenes cannot change it partway
    if not p.exists(): raise SystemExit(f"BLOCKED: no scene image {p}. Run: python run_evaluation.py scenes")
    loader.set_scene(p)
def need_audio(source, keys):
    [stimuli.reference(source, k, '') for k in keys]      # stop before any API call if a freely spoken clip has no written reference
    miss = stimuli.missing(source, keys)
    if miss: raise SystemExit(f"PENDING_HUMAN_INPUT: {len(miss)} recordings missing (e.g. {miss[:3]}). Run: python run_evaluation.py record --speaker P1")

def quota_stop(trial_id):
    """A provider limit is not an EVA failure: log it, do not store the trial, exit. The next run repeats this trial.
    Exit codes: 3 = try again (minute limit, or one Groq key used up), 5 = OpenRouter daily limit, 6 = Gemini scene limit."""
    from . import backends
    hit = [e for e in TRACE.events if re.search(r"\b(429|402)\b", str(e.get("error") or e.get("text") or "")[:300]) and e["event"].endswith("_error")]
    if not hit: return
    e = hit[0]; msg = str(e.get("error") or e.get("text")); slot = backends.ANSWER_SLOT if e["event"]=="gemini_error" and backends.NAME=="groq" else (TRACE.find("groq_slot") or {}).get("slot"); groq = e["event"] in ("llm_classify_error","summarize_error") or (e["event"]=="scene_error" and backends.NAME!="gemini") or (e["event"]=="gemini_error" and backends.NAME=="groq")
    with open(RESULTS/"quota_log.jsonl", "a") as f: f.write(json.dumps({"trial_id": trial_id, "utc": e["utc"], "stage": e["event"], "backend": backends.NAME, "groq_slot": slot if groq else None, "message": re.sub(r"org_\w+", "org_<hidden>", msg)[:900]})+"\n")
    print("QUOTA_STOP", trial_id, e["event"], slot, msg[:260], flush=True); code = 3
    if groq and re.search(r"per day|RPD|TPD", msg): backends.mark(slot)
    elif e["event"]=="gemini_error" and backends.NAME=="openrouter" and "per-day" in msg: code = 5
    elif e["event"]=="scene_error" and backends.NAME=="gemini": code = 6
    else: time.sleep(45)
    raise SystemExit(code)
def reduced(): return None if os.environ.get("EVA_FULL")=="1" else dataset("reduced_plan.json")
def nm(base, source): return base if source=="human" else base.replace("_raw", "_synthetic_raw")     # populations never share a file
def finish(row, store, exp, need="t5"):
    quota_stop(row["trial_id"])
    row.setdefault("scene_source", "reference photo (frontend/public/srm1.webp)")
    row["status"] = "success" if row.get(need) is not None and not row.get("error_type") else "failed"
    if row["status"]=="failed" and not row.get("error_type"): row["error_type"] = f"no_{need}"
    save_events(exp, row["trial_id"]); store.add(row)
    print(row["trial_id"], row["status"], row.get("e2e_t0_t5_ms"), row.get("error_type") or "", flush=True)

def wake_clips(source, i):
    """Three different recordings of the wake phrase, so a retry is a new utterance and not a replay of a missed one."""
    return [stimuli.path(source, f"W_assistant_normal_{(i+k*17)%50+1:02}") for k in range(3)]
def handsfree_trial(h, mic, wake_wavs, cmd_wav):
    """Say the wake word, wait for the Listening state, ask. Returns wake attempts used, or None."""
    for n, wav in enumerate(wake_wavs):
        mic.play(wav)
        if TRACE.wait("command_listen_start", 12, 1): break
    else: return None
    time.sleep(.4); mic.play(cmd_wav)
    TRACE.wait({"playback_end","prod_error"}, 90); TRACE.wait("listener_active", 10)
    return n+1

def t1(source="human", mode="handsfree", scene=True):
    """Process-per-configuration: hands-free, touch. The ablation is run by t1b()."""
    plan = [t for t in dataset("t1_plan.json")["trials"] if t["input_mode"]==mode and (not reduced() or t["trial_id"] in reduced()["t1_trials"])]; store = Store("T1", nm("t1_latency_raw", source))
    todo = [t for t in plan if t["trial_id"] not in store.done()]
    keys = [f"{t['question_id']}_{t['input_language']}" for t in todo]; wakes = [f"W_assistant_normal_{i+1:02}" for i in range(50)]
    need_audio(source, keys + (wakes if mode=="handsfree" else [])); loader.prepare(); need_scene()
    if mode=="touch":
        sut = Touch()
        snapshot("T1", {"mode": mode, "network": net_probe()})
        for t in todo:
            sut.reset(); err=None
            try: sut.query(stimuli.path(source, f"{t['question_id']}_{t['input_language']}"), t["input_language"]); TRACE.wait("playback_end", 90)
            except Exception as e: err=e
            _t1_row(t, "touch", source, store, err, 1)
        return
    with audio.VirtualMic() as mic:
        sut = HandsFree(); snapshot("T1", {"mode": mode, "network": net_probe()}); sut.start()
        for i,t in enumerate(todo):
            sut.reset(); loader.set_language(LANG[t["input_language"]][0])
            n = handsfree_trial(sut, mic, wake_clips(source, i), stimuli.path(source, f"{t['question_id']}_{t['input_language']}"))
            _t1_row(t, "handsfree", source, store, None if n else RuntimeError("wake word not detected in 3 attempts"), n or 3)

def _t1_row(t, mode, source, store, err, attempts, exp="T1"):
    q = next(x for x in dataset("t3_questions.json")["questions"] if x["question_id"]==t["question_id"])
    row = {**meta(exp, t["trial_id"]), **{k:v for k,v in t.items() if k!="trial_id"}, "audio_source": source, "speaker": stimuli.speaker_of(f"{t['question_id']}_{t['input_language']}") if source=="human" else None, "selected_output_language": t["input_language"],
           "reference_transcript": stimuli.reference(source, f"{t['question_id']}_{t['input_language']}", q["text"][t["input_language"]]), "expected_answer": q["expected_answer"], **build_row(mode), "wake_attempts": attempts, "retry_count": attempts-1}
    row["detected_output_language"] = m.script_language(row["generated_answer"])       # Gemini text
    row["detected_spoken_text_language"] = m.script_language(row["spoken_text"])       # after the summarizer, which may change language
    if err: row["error_type"], row["error_message"] = type(err).__name__, str(err)[:500]
    finish(row, store, exp)

def t1b(source="human"):
    """Both arms run live. One process holds one pipeline; the scene switch is flipped between arms."""
    R = {p["pair_id"]: p["order"] for p in (reduced() or {}).get("t1_pairs", [])}; pairs = [{**p, "order": R.get(p["pair_id"], p["order"])} for p in dataset("t1_plan.json")["ablation_pairs"] if not R or p["pair_id"] in R]; store = Store("T1", nm("t1_scene_ablation_groq_raw" if os.environ.get("EVA_ANSWER_BACKEND")=="groq" else "t1_scene_ablation_raw", source)); done = store.done()
    need_audio(source, [f"{p['question_id']}_{p['input_language']}" for p in pairs]); loader.prepare(); need_scene()
    with audio.VirtualMic() as mic:
        from . import hooks
        app = loader.load("app"); real = app.genai; sut = HandsFree(); snapshot("T1", {"mode": "ablation", "network": net_probe()}); sut.start()
        for i,p in enumerate(pairs):
            for arm in p["order"]:
                tid = f"T1B-{p['pair_id']}-{arm}"
                if tid in done: continue
                app.genai = real; hooks.hook_gemini(app, arm=="on"); sut.reset(); loader.set_language(LANG[p["input_language"]][0])
                n = handsfree_trial(sut, mic, wake_clips(source, i), stimuli.path(source, f"{p['question_id']}_{p['input_language']}"))
                _t1_row({**{k:v for k,v in p.items() if k!="order"}, "trial_id": tid, "input_mode": "handsfree", "scene_enabled": arm=="on"}, "handsfree", source, store,
                        None if n else RuntimeError("wake word not detected in 3 attempts"), n or 3)

def t2():
    """Production callback from the ASR result onwards (text_injection); speech synthesis is not exercised."""
    store = Store("T2", "t2_answers_raw"); loader.prepare(); done = store.done()
    order = {"memory": 0, "campus": 1, "general": 2, "visual": 3}
    qs = sorted((q for q in dataset("t2_questions.json")["questions"] if q["question_id"] not in done), key=lambda q: order[q["category"]])
    sut = HandsFree(play_tts=False); snapshot("T2"); loader.set_language("eng")
    for q in qs:
        exp = q["expected_answer"]
        if q["scene_id"]:
            sp = PRIVATE/"scenes"/f"{q['scene_id']}.jpg"
            if not (sp.exists() and sp.with_suffix(".json").exists()): print(q["question_id"], "pending: scene or its human description missing"); continue
            truth = json.loads(sp.with_suffix(".json").read_text())
            if not truth.get("approved", True): print(q["question_id"], "pending: consent of the people in the photo not confirmed"); continue
            if "How many people" in q["text"] and not truth["people"]: print(q["question_id"], truth.get("count_question") or "pending: no human count"); continue
            loader.set_scene(sp); exp = truth["people"] if "How many people" in q["text"] else truth["objects"]
        else: need_scene(REFERENCE_SCENE)
        sut.reset(); ctx = []
        for c in q["context"]:
            sut.text_turn(c); quota_stop(q["question_id"]); time.sleep(PACE_S); ctx.append({"user": c, "assistant": (TRACE.find("gemini_end") or {}).get("text")}); TRACE.reset()
        ctx and use_slot(sut.app); TRACE.emit("command_captured", injected=True); sut.text_turn(q["text"])
        row = {**meta("T2", q["question_id"]), "question_id": q["question_id"], "question_type": q["category"], "input_mode": "text_injection", "audio_source": None,
               "input_language": "en", "question": q["text"], "expected_answer": exp, "reference": q["reference"], "context_transcript": ctx, "scene_enabled": True, **build_row("handsfree")}
        row["asr_transcript"] = None; row["answer_latency_ms"] = None if row["t4"] is None else round(row["t4"]-row["t0"],1)
        row["scene_source"] = q["scene_id"] or "reference photo (frontend/public/srm1.webp)"
        finish(row, store, "T2", need="t4"); time.sleep(PACE_S)

# ---- T2-B. Deployed code has no retrieval (app.py:191-219 is commented out), so this arm is a reconstruction.
def build_index():
    """chunks.py parameters: 1000 characters, 200 overlap, BAAI/bge-large-en-v1.5, Chroma. Embeddings run locally (embed.py)."""
    import chromadb, PyPDF2
    from .embed import Embedder
    col = chromadb.PersistentClient(path=str(PRIVATE/"chroma_db")).get_or_create_collection("pdf_collection"); emb = Embedder()
    text = "".join((p.extract_text() or "")+"\n" for p in PyPDF2.PdfReader(str(HANDBOOK)).pages)
    ch = [c for c in (text[i:i+1000].strip() for i in range(0,len(text),800)) if c]
    for i in range(col.count(), len(ch)):
        col.add(documents=[ch[i]], embeddings=[emb(ch[i])], ids=[f"doc_{i}"])
        if i % 50 == 0: print(f"{i}/{len(ch)}", flush=True)
    return col, emb
def t2b():
    """Same model and system prompt; only the evidence source differs. Isolation is asserted from grounding metadata."""
    loader.prepare(); app = loader.load("app"); from . import hooks; from google.genai import types
    col, emb = build_index(); store = Store("T2", "t2_rag_vs_search_raw"); done = store.done(); need_scene(REFERENCE_SCENE); snapshot("T2B")
    real = app.genai; import random; rng = random.Random(20261227)
    for q in [q for q in dataset("t2_questions.json")["questions"] if q["category"]=="campus"]:
        arms = ["rag","search"]; rng.shuffle(arms)
        for arm in arms:
            tid = f"T2B-{q['question_id']}-{arm}"
            if tid in done: continue
            app.genai = real; hooks.hook_gemini(app, scene_enabled=False); TRACE.reset(); use_slot(app); docs=[]; prompt = f"\nUser: {q['text']} [Do not acknowledge but generate response in eng language]\nAssistant:"; err=None; t=time.monotonic()
            try:
                if arm=="rag":
                    r = col.query(query_embeddings=[emb(prompt)], n_results=3, include=["documents","distances"])
                    docs = [{"id": a, "distance": b, "text": c} for a,b,c in zip(r["ids"][0], r["distances"][0], r["documents"][0])]
                    prompt += "\n\nContext:\n"+"\n".join(d["text"] for d in docs)
                    cfg = app.types; app.types = hooks.Proxy(cfg, GenerateContentConfig=lambda tools=None: cfg.GenerateContentConfig())
                    try: app.call_llm_norm(prompt)
                    finally: app.types = cfg
                else: app.call_llm_norm(prompt)
            except Exception as e: err=e
            quota_stop(tid); g = TRACE.find("gemini_end") or {}; ms = round((time.monotonic()-t)*1000,1)
            ok = err is None and g.get("search_used") == (arm=="search")
            store.add({**meta("T2B", tid), "question_id": q["question_id"], "arm": arm, "question": q["text"], "expected_answer": q["expected_answer"], "reference": q["reference"], "generated_answer": g.get("text"),
                "rag_used": arm=="rag", "search_grounding_used": g.get("search_used"), "retrieved_sources": docs or g.get("sources"), "llm_model": g.get("model_version"), "latency_ms": ms,
                "status": "success" if ok else "failed", "error_type": type(err).__name__ if err else (None if ok else "isolation_not_met"), "error_message": str(err)[:500] if err else None}); print(tid, ok, flush=True); time.sleep(PACE_S)

def t3(source="human"):
    """Touch path: POST /upload_audio with lang = selected reply language. NOTE main.py:477-494 also passes that language to
    Scribe as language_code, so for cross-language cells the recogniser is told the wrong input language. Kept as deployed."""
    d = dataset("t3_questions.json"); d["questions"] = [q for q in d["questions"] if not reduced() or q["question_id"] in reduced()["t3_questions"]]; store = Store("T3", nm("t3_multilingual_raw", source)); done = store.done()
    need_audio(source, [f"{q['question_id']}_{l}" for q in d["questions"] for l in LANG]); loader.prepare(); need_scene(); sut = Touch(); snapshot("T3")
    for q in d["questions"]:
        for a,b in d["combinations"]:
            tid = f"T3-{q['question_id']}-{a}-{b}"
            if tid in done: continue
            sut.reset(); err=None
            try: sut.query(stimuli.path(source, f"{q['question_id']}_{a}"), b); TRACE.wait("playback_end", 90)
            except Exception as e: err=e
            r = build_row("touch"); ref = stimuli.reference(source, f"{q['question_id']}_{a}", q["text"][a]); w,c = m.wer_counts(ref, r["asr_transcript"] or ""), m.cer_counts(ref, r["asr_transcript"] or "")
            # `lang` reaches main.questions() as English/Hindi/Tamil (main.py:502)
            row = {**meta("T3", tid), "question_id": q["question_id"], "question_type": q["category"], "input_mode": "touch", "audio_source": source, "speaker": stimuli.speaker_of(f"{q['question_id']}_{a}"),
                   "input_language": a, "selected_output_language": b, "reference_transcript": ref, "expected_answer": q["expected_answer"], "scene_enabled": True, **r,
                   "detected_output_language": m.script_language(r["generated_answer"]), "word_edits": w[0], "ref_words": w[1], "char_edits": c[0], "ref_chars": c[1],
                   "tts_voice": "Anisha", "tts_locale": None, "audio_generated": bool(r["tts_bytes"]), "audio_played": r["t5"] is not None}
            row["reply_language_match"] = None if row["detected_output_language"] is None else row["detected_output_language"]==LANG[b][0]
            if err: row["error_type"], row["error_message"] = type(err).__name__, str(err)[:500]
            finish(row, store, "T3")

# ---- human scoring sheets
GUIDE = """# T2 scoring guidelines
Work alone. Do not discuss answers or open the other scorer's sheet until both are complete. Fill only `correctness` and `too_long`.
- **Correct**: states the expected answer (or an equivalent) and contains no wrong statement that matters to the question.
- **Partly correct**: contains part of the expected answer, or the right answer together with a material error.
- **Wrong**: expected answer missing, contradicted, refused, or no answer was produced.
- **spoken_changes_meaning** (`Yes`/`No`, optional): EVA speaks `spoken_version`, a summary made by a second model. Yes if it says something different from `answer`. Score `correctness` on `answer` only.
- **too_long** (`Yes`/`No`): Yes if it could not comfortably be spoken in about 15 seconds or includes detail nobody asked for.
Visual questions: judge against the scene sheet, not your own idea of the scene. Memory questions: read `context_transcript` first.
A handbook answer that differs from the 2024-25 handbook because the fact has since changed: mark against the handbook and write the discrepancy in `notes`.
Consensus rule used by the import script: agreed ratings stand; disagreements are listed for joint adjudication and never resolved automatically."""
def sheets():
    import random
    (RESULTS/"T2"/"t2_scoring_guidelines.md").write_text(GUIDE)
    def emit(rows, name, blind):
        for s in (1,2):
            p = RESULTS/"T2"/f"{name}_scorer_{s}.csv"
            if p.exists() and any(r.get("correctness") for r in read_csv(p)): print("kept (has ratings):", p.name); continue
            rs = rows[:]; random.Random(100+s).shuffle(rs); out=[]
            for r in rs:
                o = {"item_id": r["item_id"], "category": r.get("question_type"), "context_transcript": r.get("context_transcript"), "question": r["question"], "expected_answer": r["expected_answer"], "answer": r["generated_answer"], "correctness": "", "too_long": "", "spoken_version": r.get("spoken_text"), "spoken_changes_meaning": "", "notes": ""}
                if blind: o["answer"] = re.sub(r"\s*【[^】]*】", "", o["answer"] or "")      # only searched answers carry citation marks, which would reveal the method
                if blind: [o.pop(x) for x in ("category", "context_transcript", "spoken_version", "spoken_changes_meaning")]
                out.append(o)
            write_csv(p, out)
    a = Store("T2","t2_answers_raw").rows()
    if a: emit([{**r, "item_id": r["trial_id"]} for r in a], "t2", False)
    b = Store("T2","t2_rag_vs_search_raw").rows()
    if b:
        ids = list(range(1,len(b)+1)); random.Random(7).shuffle(ids); key = {f"X{i:02}": r["trial_id"] for i,r in zip(ids,b)}
        SCORING.mkdir(exist_ok=True); (SCORING/"rag_vs_search_blinding_key.json").write_text(json.dumps(key,indent=1)); inv = {v:k for k,v in key.items()}
        emit([{**r, "item_id": inv[r["trial_id"]]} for r in b], "t2_rag_vs_search", True)
def import_scores():
    """Per-scorer rates, agreement and kappa. Refuses incomplete sheets."""
    C, Y = {"correct","partly correct","wrong"}, {"yes","no"}; out, res = [], {}
    for name in ("t2","t2_rag_vs_search"):
        ps = [RESULTS/"T2"/f"{name}_scorer_{s}.csv" for s in (1,2)]
        if not all(p.exists() for p in ps): res[name]={"status":"PENDING_HUMAN_INPUT"}; continue
        S = [{r["item_id"]: r for r in read_csv(p)} for p in ps]
        bad = [(i+1,k) for i,s in enumerate(S) for k,r in s.items() if r["correctness"].strip().lower() not in C or r["too_long"].strip().lower() not in Y]
        if bad or set(S[0])!=set(S[1]): res[name]={"status":"PENDING_HUMAN_INPUT","unscored_or_invalid":len(bad)}; continue
        ids = sorted(S[0]); v = lambda s,f: [S[s][i][f].strip().lower() for i in ids]
        po,k = m.kappa(v(0,"correctness"),v(1,"correctness")); po2,k2 = m.kappa(v(0,"too_long"),v(1,"too_long"))
        res[name] = {"status":"COMPLETE","n":len(ids),"correctness":{"observed_agreement":po,"cohens_kappa":k},"too_long":{"observed_agreement":po2,"cohens_kappa":k2}, "to_adjudicate":[i for i in ids if S[0][i]["correctness"].strip().lower()!=S[1][i]["correctness"].strip().lower()]}
        key = json.loads((SCORING/"rag_vs_search_blinding_key.json").read_text()) if name!="t2" else {}
        grp = (lambda i: S[0][i]["category"]) if name=="t2" else (lambda i: key[i].rsplit("-",1)[1])
        for s in (0,1):
            for g in sorted({grp(i) for i in ids})+["overall"]:
                r = [S[s][i] for i in ids if g=="overall" or grp(i)==g]; f = lambda c: round(100*sum(x["correctness"].strip().lower()==c for x in r)/len(r),1)
                out.append({"dataset":name,"scorer":s+1,"group":g,"n":len(r),"pct_correct":f("correct"),"pct_partly":f("partly correct"),"pct_wrong":f("wrong"),"pct_too_long":round(100*sum(x["too_long"].strip().lower()=="yes" for x in r)/len(r),1)})
    (RESULTS/"T2"/"t2_inter_rater_agreement.json").write_text(json.dumps(res,indent=1))
    if out: write_csv(RESULTS/"T2"/"t2_quality_summary.csv", out)
    print(json.dumps(res,indent=1))
def scenes():
    """Capture 5 webcam scenes and have a person write down the ground truth before any model sees them."""
    import cv2; d = PRIVATE/"scenes"; d.mkdir(parents=True, exist_ok=True)
    for i in range(1,6):
        p = d/f"scene{i}.jpg"
        if p.exists(): continue
        input(f"\nScene {i}/5: arrange a different scene (vary people 0-3 and objects; consenting people only). Enter to capture > ")
        cap = cv2.VideoCapture(0)
        for _ in range(15): ok,fr = cap.read()
        cap.release()
        if not ok: raise SystemExit("webcam read failed")
        cv2.imwrite(str(p),fr); p.with_suffix(".json").write_text(json.dumps({"people": input("  How many people are visible? > "), "objects": input("  Main visible objects, comma separated > ")},ensure_ascii=False))
