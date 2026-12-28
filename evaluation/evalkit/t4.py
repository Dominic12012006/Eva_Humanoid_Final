"""T4 wake word: the deployed mechanism is SpeechRecognition energy VAD + Google Web Speech (en-US) + substring test."""
import subprocess, time, wave
import numpy as np
from . import audio, loader, stimuli
from .common import dataset, meta, save_events, snapshot
from .paths import PRIVATE, RECORDINGS
from .pipeline import HandsFree
from .store import Store
from .trace import TRACE
CORPUS = PRIVATE/"corpus"
LEAD, TAIL = 1.5, 4.0
def readwav(p, rate=24000):
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(p),"-f","s16le","-ac","1","-ar",str(rate),"-"]); return np.frombuffer(raw, np.int16).astype(np.float32)
def writewav(p, x, rate=24000):
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p),"wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(np.clip(x,-32768,32767).astype(np.int16).tobytes())
def synth_stimuli():
    """50 clean + 30 noisy per word. Noise = other people talking (LibriSpeech) at the planned SNR, before, during and after."""
    p = dataset("t4_plan.json"); loader.load_env(); rng = np.random.default_rng(20261227); babble = readwav(PRIVATE/"negative_0.wav")
    for w in p["wake_words"]:
        for cond in ("normal","noise"):
            for i in range(p[cond]):
                v = stimuli.VOICES[i//10]; key = f"W_{w}_{cond}_{i+1:02}"
                clean = stimuli.synth(p["carriers"][i%10].format(w.capitalize()), f"clean/W_{w}_{i+1:02}", v)
                out = stimuli.path("synthetic", key)
                if out.exists(): continue
                x = readwav(clean)
                if cond=="noise":
                    n = int((LEAD+TAIL)*24000)+len(x); s = rng.integers(0,len(babble)-n); b = babble[s:s+n]
                    act = lambda y: np.sqrt(np.mean(y[np.abs(y)>200]**2)); b = b*act(x)/act(b)/10**(p["noise_snr_db"]/20); b[int(LEAD*24000):int(LEAD*24000)+len(x)] += x; x = b
                writewav(out, x)
def run(word, source="synthetic", conds=("normal","noise")):
    p = dataset("t4_plan.json"); store = Store("T4","t4_wake_word_raw"); done = store.done(); loader.prepare(word, sandbox=str(PRIVATE/f"sandbox_{word}"), allow_missing_groq=True)
    with audio.VirtualMic() as mic:
        h = HandsFree(wake_only=True, play_tts=False); snapshot("T4", {"wake_word": word, "source": source}); h.start()
        for cond in conds:
            for i in range(p[cond]):
                key = f"W_{word}_{cond}_{i+1:02}"; tid = f"T4-{source}-{key}"; f = stimuli.path(source,key)
                if tid in done: continue
                if not f.exists(): print("missing", key); continue
                h.reset(); mic.play(f); start = TRACE.find("stimulus_start")["mono_ns"]/1e6; dur = audio.duration(f)
                end = start + 1000*(dur-(TAIL if cond=="noise" and source=="synthetic" else 0))
                TRACE.wait("command_listen_start", 6)
                act = TRACE.find("command_listen_start"); heard = [e["text"] for e in TRACE.all("wake_asr_end")]; errs = TRACE.all("wake_asr_error")
                reqfail = any(e["error_type"]=="RequestError" for e in errs); ms = lambda e: None if e is None else round(e["mono_ns"]/1e6-end,1)
                store.add({**meta("T4",tid), "configured_wake_word": word, "phrase": p["carriers"][i%10].format(word.capitalize()), "speaker": stimuli.VOICES[i//10] if source=="synthetic" else stimuli.speaker_of(key), "acoustic_condition": cond,
                    "audio_source": source, "snr_db": p["noise_snr_db"] if cond=="noise" and source=="synthetic" else None, "distance_m": None, "expected_activation": True, "actual_activation": act is not None, "heard": heard,
                    "wake_completed_utc": None, "phrase_captured_after_ms": ms(TRACE.find("phrase_captured")), "google_ms": next((round((b["mono_ns"]-a["mono_ns"])/1e6,1) for a,b in zip(TRACE.all("wake_asr_start"),TRACE.all("wake_asr_end")) if word in b["text"].lower()),None),
                    "activation_latency_ms": ms(act), "listening_state_utc": act and act["utc"], "status": "failed" if reqfail and not act else "success", "error_type": "RequestError" if reqfail and not act else None,
                    "miss_reason": None if act else ("service_error" if reqfail else "transcribed_without_word" if heard else "not_understood" if errs else "no_phrase_captured")})
                save_events("T4",tid); print(tid, act is not None, heard, flush=True)
                if act: TRACE.wait("listener_active",8)
                time.sleep(.3)
def negative(word, part):
    """One continuous stretch of negative speech, in real time, against the live listener."""
    f = PRIVATE/f"negative_{part}.wav"; store = Store("T4","t4_negative_monitoring"); tid = f"T4C-{word}-part{part}"
    if tid in store.done(): return
    loader.prepare(word, sandbox=str(PRIVATE/f"sandbox_neg_{word}_{part}"), allow_missing_groq=True)
    with audio.VirtualMic() as mic:
        h = HandsFree(wake_only=True, play_tts=False); h.start(); h.reset(); a = TRACE.emit("monitor_start"); subprocess.run(["paplay",f"--device={mic.name}",str(f)],check=True); time.sleep(4); b = TRACE.emit("monitor_end")
        acts = TRACE.all("command_listen_start"); heard = TRACE.all("wake_asr_end"); errs = TRACE.all("wake_asr_error")
        store.add({**meta("T4",tid), "configured_wake_word": word, "audio_source": "public corpus, human read speech (LibriSpeech dev-clean-2, CC BY 4.0)", "audio_file": f.name, "active_monitoring_s": round((b["mono_ns"]-a["mono_ns"])/1e9,1), "phrases_captured": len(TRACE.all("phrase_captured")),
            "phrases_transcribed": len(heard), "not_understood": sum(e["error_type"]=="UnknownValueError" for e in errs), "service_errors": sum(e["error_type"]=="RequestError" for e in errs), "false_activations": len(acts),
            "triggering_text": [e["text"] for e in heard if word in e["text"].lower()], "status": "success"}); save_events("T4",tid); print(tid, len(acts), flush=True)
def build_negative(parts=4, minutes=15):
    """Concatenate utterances whose reference transcript lacks both wake words as whole words; 1.6 s gaps end each phrase."""
    import re, json
    T = {}
    for t in CORPUS.rglob("*.trans.txt"):
        for l in t.read_text().splitlines(): k,s = l.split(" ",1); T[k]=(t.parent/f"{k}.flac", s)
    ks = sorted(k for k,(p,s) in T.items() if p.exists() and not re.search(r"\b(EVA|ASSISTANTS?)\b", s)); np.random.default_rng(20261227).shuffle(ks); it = iter(ks); man=[]
    for n in range(parts):
        buf, L = [], 0
        while L < minutes*60*24000:
            k = next(it); x = readwav(T[k][0]); buf += [x, np.zeros(int(1.6*24000),np.float32)]; L += len(x)+int(1.6*24000); man.append({"part":n,"id":k,"text":T[k][1]})
        writewav(PRIVATE/f"negative_{n}.wav", np.concatenate(buf))
    from .paths import RESULTS
    (RESULTS/"T4"/"negative_manifest.json").write_text(json.dumps({"speakers":len({m["id"].split("-")[0] for m in man}),"excluded_with_wake_word":len(T)-len(ks),"utterances":man},indent=0)); print(len(man),"utterances")
