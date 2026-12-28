"""Drivers for the two production paths, plus the row builder shared by every query experiment."""
import subprocess, threading, time, types
from . import audio, backends, hooks, loader
from .trace import TRACE

def use_slot(app):
    """New key slot per trial. Returns False when no key has quota left."""
    slot = backends.next_slot()
    if slot is None: print("ALL_GROQ_KEYS_EXHAUSTED", flush=True); raise SystemExit(4)
    import os
    app.groq_client = app.Groq(api_key=os.environ[slot], max_retries=0); TRACE.emit("groq_slot", slot=slot)

LANG = {"en": ("eng", "English"), "hi": ("hin", "Hindi"), "ta": ("tam", "Tamil")}

class HandsFree:
    """dashboard_listen_fin.py: background listener -> Google wake check -> listen() -> Scribe('eng') -> ..."""
    def __init__(self, scene_enabled=True, chunk_adapter=True, play_tts=True, wake_only=False):
        self.app = loader.load("app"); self.wake_only = wake_only        # wake-only (T4) runs never reach Groq, so they need no key
        hooks.hook_gemini(self.app, scene_enabled)
        for f in ("llm_classify", "summarize"): hooks.wrap(self.app, f, f)
        self.tts = loader.load("ttsmurf"); hooks.hook_tts(self.tts, chunk_adapter)
        self.voice = loader.load("voice"); hooks.wrap(self.voice, "audio_to_text", "asr", lambda r, a, k: {"text": r, "language_code": a[1]})
        self.d = d = loader.load("dashboard_listen_fin")       # binds the wrapped functions at import
        for m in (d, self.app, self.voice, self.tts): hooks.hook_print(m)
        hooks.wrap(d.r, "recognize_google", "wake_asr", lambda r, a, k: {"text": r})
        for f in ("rag_query", "call_llm_norm"): hooks.wrap(d, f, f)
        self._wrap_listen(wake_only)
        real_play = d.play_streaming_audio
        def play(text, user="", ros_node=None):
            TRACE.emit("tts_requested", text=text, user=user)
            if play_tts: return real_play(text, user, ros_node=ros_node)
        d.play_streaming_audio = play
        real_db = d.record_answer
        d.record_answer = lambda a: (real_db(a), TRACE.emit("turn_done"))[0]
        end = time.monotonic() + 15
        while d.tts_node is None and time.monotonic() < end: time.sleep(.05)
        if d.tts_node is None: raise RuntimeError("production ROS node did not start")
        hooks.hook_node(d.tts_node)

    def _wrap_listen(self, wake_only):
        r, sr, orig = self.d.r, self.d.sr, self.d.r.listen
        def listen(source, timeout=None, phrase_time_limit=None, **k):
            command = timeout == 5                              # dashboard_listen_fin.py:201; background passes 1
            if command:
                TRACE.emit("command_listen_start")
                if wake_only: raise sr.WaitTimeoutError("T4: activation recorded, command capture skipped")
            audio_data = orig(source, timeout=timeout, phrase_time_limit=phrase_time_limit, **k)
            TRACE.emit("command_captured" if command else "phrase_captured", pause_threshold=r.pause_threshold)
            return audio_data
        r.listen = listen
        lib = r.listen_in_background
        def lib_bg(*a, **k):
            s = lib(*a, **k); TRACE.emit("listener_active"); return s
        r.listen_in_background = lib_bg

    def start(self, timeout=30):
        threading.Thread(target=self.d.start_listening, daemon=True, name="prod-listener").start()
        if not TRACE.wait("listener_active", timeout): raise RuntimeError("listener did not start")
        time.sleep(.5)

    def reset(self):
        self.d.conversation_history.clear(); TRACE.reset(); (self.wake_only or use_slot(self.app))

    def text_turn(self, command, timeout=120):
        """Post-ASR text injection: the ORIGINAL callback runs with the wake check and ASR results supplied.
        Used only for experiments that do not evaluate speech recognition; rows are labelled text_injection."""
        d = self.d
        rec = types.SimpleNamespace(recognize_google=lambda a: "assistant", listen=lambda *a, **k: object())
        stub_audio = types.SimpleNamespace(get_wav_data=lambda: b"\0" * 2000)
        class NullMic:
            def __enter__(self): return self
            def __exit__(self, *a): pass
        keep = d.audio_to_text, d.sr, d.restart_listener, d.stop_listening
        d.audio_to_text = lambda a, c: (TRACE.emit("asr_end", text=command, injected=True), command)[1]
        d.sr = hooks.Proxy(keep[1], Microphone=NullMic); d.restart_listener = lambda: None
        d.stop_listening = lambda wait_for_stop=False: None
        try: d.callback(rec, stub_audio)
        finally: d.audio_to_text, d.sr, d.restart_listener, d.stop_listening = keep

class Touch:
    """main.py POST /upload_audio, i.e. what the dashboard mic button sends when recording stops."""
    def __init__(self, scene_enabled=True, chunk_adapter=True, port=8077):
        import uvicorn
        self.app = loader.load("app"); hooks.hook_gemini(self.app, scene_enabled)
        hooks.wrap(self.app, "llm_classify", "llm_classify")
        self.tts = loader.load("ttsmurf"); hooks.hook_tts(self.tts, chunk_adapter)
        self.voice = loader.load("voice"); hooks.wrap(self.voice, "audio_to_text_button", "asr", lambda r, a, k: {"text": r, "language_code": a[1]})
        self.m = m = loader.load("main")
        for f in ("rag_query", "call_llm_norm"): hooks.wrap(m, f, f)
        for x in (m, self.app, self.voice, self.tts): hooks.hook_print(x)
        real = m.play_streaming_audio
        m.play_streaming_audio = lambda *a, **k: (TRACE.emit("tts_requested", text=a[0]), real(*a, **k))[1]
        self.url = f"http://127.0.0.1:{port}"
        self.server = uvicorn.Server(uvicorn.Config(m.app, host="127.0.0.1", port=port, log_level="error"))
        threading.Thread(target=self.server.run, daemon=True, name="uvicorn").start()
        end = time.monotonic() + 30
        while not self.server.started:
            if time.monotonic() > end: raise RuntimeError("backend did not start")
            time.sleep(.1)
        import httpx
        self.http = httpx.Client(timeout=120); self.http.get(self.url + "/openapi.json")   # connection set-up is not part of a trial
    def reset(self): TRACE.reset(); use_slot(self.app)
    def query(self, wav, lang, timeout=120):
        data = open(wav, "rb").read()
        TRACE.emit("touch_submit")                              # recorder.onstop -> fetch
        r = self.http.post(self.url + "/upload_audio", files={"file": ("blob", data, "audio/wav")},
                       data={"lang": LANG[lang][1]}, timeout=timeout)
        TRACE.emit("http_response", status=r.status_code)
        r.raise_for_status()
        return r.json()

# ---------------------------------------------------------------- row builder
def build_row(mode):
    """Timestamps t0..t6 (monotonic ms from t0) and stage durations from the trace.
    Stage durations come from each stage's own start/end events, never from subtracting neighbours."""
    g = lambda n, last=False: TRACE.find(n, last)
    ms = lambda e: None if e is None else e["mono_ns"] / 1e6
    t0 = g("touch_submit") if mode == "touch" else g("command_captured")
    pts = {"t0": t0, "t1": g("asr_end"), "t2": g("llm_classify_end"), "t3": g("scene_end"),
           "t4": g("gemini_end"), "t5": g("playback_start"), "t6": g("playback_end") if g("playback_start") else None}
    row = {k: ms(v) for k, v in pts.items()}
    row.update({k + "_utc": v and v["utc"] for k, v in pts.items()})
    def span(a, b):
        x, y = g(a), g(b)
        return None if not (x and y) else round((y["mono_ns"] - x["mono_ns"]) / 1e6, 2)
    row.update(
        asr_ms=span("asr_start", "asr_end"), classifier_ms=span("llm_classify_start", "llm_classify_end"),
        scene_ms=span("scene_start", "scene_end"), gemini_ms=span("gemini_start", "gemini_end"),
        summarize_ms=span("summarize_start", "summarize_end"), tts_first_chunk_ms=span("tts_request_start", "tts_first_chunk"),
        tts_to_playback_ms=span("tts_request_start", "playback_start"), playback_ms=span("playback_start", "playback_end"),
        wake_asr_ms=span("wake_asr_start", "wake_asr_end"))
    d = lambda a, b: None if row[a] is None or row[b] is None else round(row[b] - row[a], 2)
    row["e2e_t0_t5_ms"], row["total_t0_t6_ms"] = d("t0", "t5"), d("t0", "t6")
    se = g("stimulus_end", last=True)
    if mode == "handsfree" and se and pts["t5"]:                # known acoustic end of injected recording
        row["speech_file_end_to_t5_ms"] = round((pts["t5"]["mono_ns"] - se["mono_ns"]) / 1e6, 2)
    talk = [e for e in TRACE.all("ros_publish") if e["topic"] == "talk_state" and e["payload"] == "talking"]
    row["talking_published_before_playback_ms"] = None if not (talk and pts["t5"]) else round((pts["t5"]["mono_ns"] - talk[0]["mono_ns"]) / 1e6, 2)
    row["playback_output_latency_ms"] = (pts["t5"] or {}).get("output_latency_ms")
    G, SC, A, TS = g("gemini_end") or {}, g("scene_end") or {}, g("asr_end") or {}, g("tts_stream_end") or {}
    row.update(asr_transcript=A.get("text"), asr_language_code=A.get("language_code"), generated_answer=G.get("text"),
               spoken_text=(g("tts_request_start") or g("tts_requested") or {}).get("text"), scene_description=SC.get("text"),
               search_grounding_used=G.get("search_used"), retrieved_sources=G.get("sources"), search_queries=G.get("search_queries"),
               llm_model=G.get("model_version"), scene_model=SC.get("model_version"),
               rag_used=False,                                  # app.py:211-219 retrieves nothing
               image_flag=bool(g("rag_query_start")), tts_bytes=TS.get("bytes"), tts_bytes_kept=TS.get("bytes_kept_by_filter"),
               usage={"scene": [SC.get(k) for k in ("tokens_in", "tokens_out", "tokens_thought")],
                      "gemini": [G.get(k) for k in ("tokens_in", "tokens_out", "tokens_thought")],
                      "tts_chars": (g("tts_request_start") or {}).get("chars")})
    errs = [e for e in TRACE.events if e["event"].endswith("_error")]
    row["groq_answer_key_slot"] = backends.ANSWER_SLOT if backends.NAME == "groq" else None
    row["scene_model"] = (g("scene_end") or {}).get("model_version")
    row["groq_key_slot"], row["answer_backend"], row["search_tool"] = (g("groq_slot") or {}).get("slot"), backends.NAME, backends.SEARCH
    row["error_type"] = errs[0].get("error_type") or errs[0]["event"] if errs else None
    row["error_message"] = (errs[0].get("error") or errs[0].get("text")) if errs else None
    return row

def net_probe():
    try:
        out = subprocess.run(["ping", "-c", "3", "-i", "0.3", "-W", "2", "generativelanguage.googleapis.com"], capture_output=True, text=True, timeout=10).stdout
        return out.strip().splitlines()[-1].split("=")[1].split("/")[1].strip() + " ms avg RTT"
    except Exception: return None
