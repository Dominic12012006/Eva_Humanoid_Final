"""Timing hooks around production callables. Hooks call through to the original and re-raise its errors.
The only behavioural switches are explicit: scene_enabled=False, murf_chunk_adapter, play_tts=False."""
import types as _t
from . import backends
from .trace import TRACE

STAGE_ERRORS = ("Error in callback", "Error transcribing audio", "Google STT request failed")

def wrap(obj, attr, name, post=None):
    orig = getattr(obj, attr)
    def f(*a, **k):
        TRACE.emit(name + "_start")
        try:
            r = orig(*a, **k)
        except BaseException as e:
            TRACE.emit(name + "_error", error_type=type(e).__name__, error=str(e)[:1500]); raise
        TRACE.emit(name + "_end", **(post(r, a, k) if post else {}))
        return r
    f.__wrapped__ = orig
    setattr(obj, attr, f)

class Proxy:
    """Attribute pass-through with overrides."""
    def __init__(self, target, **over): self.__dict__.update(over); self.__dict__["_t"] = target
    def __getattr__(self, n): return getattr(self.__dict__["_t"], n)

def hook_print(mod):
    def p(*a, **k):
        s = " ".join(str(x) for x in a)
        TRACE.emit("prod_error" if s.startswith(STAGE_ERRORS) else "prod_print", text=s[:2000])
    mod.print = p

def _gemini_info(r):
    u, c = r.usage_metadata, (r.candidates or [None])[0]
    g = getattr(c, "grounding_metadata", None)
    src = [{"title": x.web.title, "uri": x.web.uri} for x in (getattr(g, "grounding_chunks", None) or []) if x.web]
    q = list(getattr(g, "web_search_queries", None) or [])
    src, q = src or getattr(r, "_sources", []), q or getattr(r, "_queries", [])
    return {"text": r.text, "model_version": r.model_version, "tokens_in": getattr(u, "prompt_token_count", None),
            "tokens_out": getattr(u, "candidates_token_count", None), "tokens_thought": getattr(u, "thoughts_token_count", None),
            "search_queries": q, "sources": src, "search_used": bool(q or src)}

def hook_gemini(app, scene_enabled=True):
    real = app.genai
    class Models:
        def __init__(self, m): self._m = m
        def generate_content(self, *, model, contents, config=None):
            stage = "scene" if isinstance(contents, list) else "gemini"
            if stage == "scene" and not scene_enabled:
                TRACE.emit("scene_skipped"); return _t.SimpleNamespace(text="")
            TRACE.emit(stage + "_start", model=(model if backends.NAME == "gemini" else backends.SCENE_MODEL) if stage == "scene" else backends.MODELS[backends.NAME])
            try:
                r = self._m.generate_content(model=model, contents=contents, config=config) if backends.NAME == "gemini" else backends.scene(contents, app.groq_client) if stage == "scene" else backends.answer(contents, app.groq_client, bool(config and config.tools))
            except BaseException as e:
                TRACE.emit(stage + "_error", error_type=type(e).__name__, error=str(e)[:1500]); raise
            TRACE.emit(stage + "_end", **_gemini_info(r))
            return r
    def Client(*a, **k):
        c = real.Client(*a, **k)
        return Proxy(c, models=Models(c.models), _keep=c)
    app.genai = Proxy(real, Client=Client)

def hook_tts(tts, chunk_adapter=True):
    """Murf request, first chunk, playback start/end. chunk_adapter asks the SDK for 3840-byte reads, the
    size ttsmurf.py:147 requires; without it every chunk is discarded on this laptop."""
    real_client, real_pa = tts.client, tts.pyaudio
    def stream(**k):
        if chunk_adapter: k["request_options"] = {"chunk_size": tts.FRAME_SIZE}
        TRACE.emit("tts_request_start", chars=len(k["text"]), voice=k["voice_id"], model=k["model"], text=k["text"])
        n = b = kept = 0
        try:
            for ch in real_client.text_to_speech.stream(**k):
                if not n: TRACE.emit("tts_first_chunk", bytes=len(ch))
                n += 1; b += len(ch); kept += len(ch) if len(ch) == 3840 else 0
                yield ch
        except BaseException as e:
            TRACE.emit("tts_error", error_type=type(e).__name__, error=str(e)[:1500]); raise
        TRACE.emit("tts_stream_end", chunks=n, bytes=b, bytes_kept_by_filter=kept)
    tts.client = Proxy(real_client, text_to_speech=_t.SimpleNamespace(stream=stream))

    class Out:
        def __init__(self, s): self._s, self._n = s, 0
        def write(self, frame):
            if not self._n:
                TRACE.emit("playback_start", output_latency_ms=round(self._s.get_output_latency()*1000, 1))
            self._n += 1
            return self._s.write(frame)
        def stop_stream(self):
            self._s.stop_stream()                       # returns once queued audio has been played
            TRACE.emit("playback_end", frames=self._n)
        def close(self): self._s.close()
    class PA:
        def __init__(self): self._p = real_pa.PyAudio()
        def open(self, **k): return Out(self._p.open(**k))
        def terminate(self): self._p.terminate()
    tts.pyaudio = Proxy(real_pa, PyAudio=PA)

def hook_node(node):
    """Record each production publish call as well as performing it on real ROS."""
    for attr, topic in (("arm_pub", "arm_state"), ("talk_pub", "talk_state")):
        pub = getattr(node, attr)
        def publish(msg, pub=pub, topic=topic):
            pub.publish(msg); TRACE.emit("ros_publish", topic=topic, payload=msg.data)
        setattr(node, attr, Proxy(pub, publish=publish))

def start_subscriber():
    """Independent rclpy subscriber, own context, confirming that messages really arrive."""
    import rclpy, threading
    from rclpy.executors import SingleThreadedExecutor
    from std_msgs.msg import String, UInt16
    ctx = rclpy.Context(); rclpy.init(context=ctx)
    n = rclpy.create_node("eva_eval_listener", context=ctx)
    for topic, typ in (("arm_state", String), ("talk_state", String), ("/place", String), ("neck_angle", UInt16)):
        n.create_subscription(typ, topic, lambda m, t=topic.strip("/"): TRACE.emit("ros_receive", topic=t, payload=str(m.data)), 50)
    ex = SingleThreadedExecutor(context=ctx); ex.add_node(n)
    threading.Thread(target=ex.spin, daemon=True, name="eval-ros").start()
    return n
