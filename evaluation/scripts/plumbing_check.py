"""DRY RUN of the harness, not an experiment. Groq and Gemini are STUBBED with fixed text; microphone path, Google wake check,
Scribe, Murf, playback, ROS and trace are real. Prints to the terminal only; never writes to results/."""
import json, os, sys, pathlib, types, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); os.environ["ROS_LOCALHOST_ONLY"]="1"; os.environ["ROS_DOMAIN_ID"]="78"
from evalkit import audio, loader, stimuli
from evalkit.pipeline import HandsFree, Touch, build_row
from evalkit.trace import TRACE
from evalkit.t123 import handsfree_trial
mode = sys.argv[1]
loader.prepare(sandbox=str(pathlib.Path(__file__).resolve().parents[1]/f"sandbox/plumb_{mode}"), allow_missing_groq=True)
app = loader.load("app"); N = types.SimpleNamespace
app.groq_client = N(chat=N(completions=N(create=lambda **k: N(choices=[N(message=N(content="NO" if "decide if" in k["messages"][0]["content"] else "This is a dry run of the harness."))]))))
class M:
    def generate_content(self, **k): time.sleep(.2); return N(text="DRY RUN", model_version="stub", usage_metadata=N(), candidates=[None])
from evalkit.hooks import Proxy
app.genai = Proxy(app.genai, Client=lambda *a, **k: N(models=M()))
open(loader.S+"saved_frame.jpg","wb").write(b"stub")
q = stimuli.path("synthetic","S06_en"); w = stimuli.path("synthetic","W_assistant_normal_01")
if mode == "handsfree":
    with audio.VirtualMic() as mic:
        s = HandsFree(); s.start(); s.reset(); n = handsfree_trial(s, mic, w, q); r = build_row("handsfree"); print("wake attempts", n)
else:
    s = Touch(); s.reset(); s.query(q, "en"); TRACE.wait("playback_end", 30); r = build_row("touch")
print("\n".join(f"{(e['mono_ns']-TRACE.events[0]['mono_ns'])/1e6:9.0f} {e['event']} {str(e.get('topic') or e.get('text') or e.get('error') or '')[:60]} {e.get('payload','')}" for e in TRACE.events))
print(json.dumps({k:v for k,v in r.items() if v is not None and not k.endswith('_utc')}, ensure_ascii=False)[:2500]); sys.stdout.flush(); os._exit(0)
