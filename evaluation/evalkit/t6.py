"""T6 speech-to-action. Production rules: detect_place() on transcript then answer; arm keywords on transcript in play_streaming_audio()."""
import subprocess, time, types, signal
from . import audio, hooks, loader, stimuli
from .common import dataset, meta, save_events, snapshot
from .paths import RESULTS
from .pipeline import HandsFree, build_row
from .store import Store
from .trace import TRACE
def bag(name):
    d = RESULTS/"ros_bags"/f"{name}_{time.strftime('%Y%m%dT%H%M%S')}"
    return subprocess.Popen(["ros2","bag","record","-o",str(d),"/arm_state","/talk_state","/place","/neck_angle"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def wait_bag(node, timeout=30):
    """Block until the recorder has subscribed (the evaluation listener is subscriber 1, the bag is 2)."""
    end = time.monotonic()+timeout
    while node.arm_pub.get_subscription_count() < 2:
        if time.monotonic() > end: raise RuntimeError("ros2 bag did not subscribe")
        time.sleep(.2)
def outcome(q, place):
    arm = [e for e in TRACE.all("ros_publish") if e["topic"]=="arm_state"]; topic = [e for e in TRACE.all("ros_receive") if e["topic"]=="place"]
    acts = [e["payload"] for e in arm] + ([f"place:{place}"] if place else []); exp = q["expected_action"]
    return {"question_id": q["question_id"], "utterance": q["text"], "polarity": q["polarity"], "expected_action": exp, "actual_actions": acts, "actual_action": "+".join(acts) or "none",
            "expected_topic": None if exp=="none" else "/place" if exp.startswith("place") else "arm_state", "actual_topics": sorted({e["topic"] for e in TRACE.all("ros_receive") if e["topic"]!="talk_state"}),
            "arm_payload": arm[0]["payload"] if arm else None, "arm_received": any(e["topic"]=="arm_state" for e in TRACE.all("ros_receive")), "place_file_written": place, "place_topic_messages": len(topic),
            "correct_action": acts==([] if exp=="none" else [exp]), "expected_action_present": exp!="none" and exp in acts, "false_activation": exp=="none" and bool(acts), "extra_actions": [a for a in acts if a!=exp],
            "correct_message": (None if exp=="none" else exp in [e["payload"] for e in TRACE.all("ros_receive")] if not exp.startswith("place") else any(e["payload"]==exp[6:] for e in topic))}
def rules_only():
    """Text-only diagnostic: the real detect_place() and play_streaming_audio() with real local ROS; no ASR, no LLM answer, no TTS audio."""
    loader.prepare(sandbox=str(RESULTS.parent/"sandbox/t6"), allow_missing_groq=True); sub=hooks.start_subscriber(); store=Store("T6","t6_rules_text_diagnostic_raw"); done=store.done(); h=HandsFree(); snapshot("T6",{"mode":"text_rules"})
    h.tts.client = types.SimpleNamespace(text_to_speech=types.SimpleNamespace(stream=lambda **k: iter(())))      # TTS out of scope here
    b=bag("t6_rules"); wait_bag(h.d.tts_node)
    for q in dataset("t6_action_questions.json")["utterances"]:
        tid="T6R-"+q["question_id"]
        if tid in done: continue
        TRACE.reset(); t0=TRACE.emit("text_ready"); place=h.d.detect_place(q["text"]); TRACE.emit("place_checked")
        h.d.play_streaming_audio("x", q["text"], ros_node=h.d.tts_node); TRACE.wait("playback_end",5); time.sleep(.15)
        r=outcome(q,place); a=next((e for e in TRACE.all("ros_publish") if e["topic"]=="arm_state"),None); c=next((e for e in TRACE.all("ros_receive") if e["topic"]=="arm_state"),None)
        r.update(rule_to_arm_publish_ms=a and round((a["mono_ns"]-t0["mono_ns"])/1e6,2), publish_to_receive_ms=a and c and round((c["mono_ns"]-a["mono_ns"])/1e6,2), talking_messages_without_audio=sum(e["topic"]=="talk_state" and e["payload"]=="talking" for e in TRACE.all("ros_publish")))
        store.add({**meta("T6-rules",tid),"input_mode":"text_only_diagnostic","audio_source":None,"asr_transcript":None,**r,"status":"success"}); save_events("T6",tid)
    b.send_signal(signal.SIGINT); b.wait(30); print("done")
def primary(source="human"):
    from .t123 import nm, reduced
    qs=[q for q in dataset("t6_action_questions.json")["utterances"] if not reduced() or q["question_id"] in reduced()["t6"]]
    if source=="synthetic":
        loader.load_env(); [stimuli.synth(q["text"],q["question_id"],"Samar") for q in qs]
    miss=stimuli.missing(source,[q["question_id"] for q in qs])
    if miss: raise SystemExit(f"PENDING_HUMAN_INPUT: {len(miss)} action recordings missing. Run: python run_evaluation.py record --speaker P1 --group actions")
    from .t123 import finish, handsfree_trial, need_scene, wake_clips
    store=Store("T6",nm("t6_actions_raw",source)); done=store.done(); loader.prepare(); need_scene(); hooks.start_subscriber()
    with audio.VirtualMic() as mic:
        h=HandsFree(); snapshot("T6",{"mode":"speech"}); h.start(); b=bag("t6_speech"); wait_bag(h.d.tts_node)
        for i,q in enumerate(qs):
            tid="T6-"+q["question_id"]
            if tid in done: continue
            import os; pf=loader.S+"pending_place.txt"; os.path.exists(pf) and os.remove(pf); h.reset(); loader.set_language("eng")
            n=handsfree_trial(h,mic,wake_clips(source,i),stimuli.path(source,q["question_id"])); r=build_row("handsfree"); o=outcome(q,loader.sandbox_file("pending_place.txt"))
            t0=TRACE.find("command_captured"); a=next((e for e in TRACE.all("ros_publish") if e["topic"]=="arm_state"),None)
            o["speech_to_arm_publish_ms"]=None if not(t0 and a) else round((a["mono_ns"]-t0["mono_ns"])/1e6,1); o["speech_to_place_publish_ms"]=None; o["place_from"]=None if not o["place_file_written"] else "transcript" if h.d.detect_place(r["asr_transcript"] or "") else "answer"
            row={**meta("T6",tid),"input_mode":"handsfree","audio_source":source,"speaker":stimuli.speaker_of(q["question_id"]),"input_language":"en","scene_enabled":True,"reference_transcript":q["text"],**o,**r,"wake_attempts":n}
            if not n: row["error_type"]="wake_not_detected"
            finish(row,store,"T6")
        b.send_signal(signal.SIGINT); b.wait(30)
