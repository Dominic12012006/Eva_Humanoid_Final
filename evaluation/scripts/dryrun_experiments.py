"""DRY RUN of the experiment runners with STUBBED Groq/Gemini and synthetic audio, two trials each.
Output goes to the directory given as argv[2]; nothing is written to results/."""
import json, os, sys, pathlib, types, time
R = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R)); os.environ.update(ROS_LOCALHOST_ONLY="1", ROS_DOMAIN_ID="79", groq_api="stub")
from evalkit import paths; T = pathlib.Path(sys.argv[2])/sys.argv[1]; T.mkdir(parents=True, exist_ok=True)
paths.RESULTS, paths.SCORING = T/"results", T/"scoring"; (paths.RESULTS/"T2").mkdir(parents=True, exist_ok=True)
from evalkit import common, loader, stimuli, t123, t6, store
common.RESULTS = t123.RESULTS = t6.RESULTS = store.RESULTS = paths.RESULTS; t123.SCORING = paths.SCORING
N = types.SimpleNamespace; which = sys.argv[1]
class M:
    def generate_content(self, **k): time.sleep(.1); return N(text="DRY RUN", model_version="stub", usage_metadata=N(), candidates=[None])
def fix_app():
    from evalkit.hooks import Proxy
    app = load0("app")
    if not getattr(app, "_stub", 0):
        app._stub = 1; app.genai = Proxy(app.genai, Client=lambda *a, **k: N(models=M()))
        app.groq_client = N(chat=N(completions=N(create=lambda **k: N(choices=[N(message=N(content="NO" if "decide if" in k["messages"][0]["content"] else "Dry run."))]))))
    return app
load0 = loader.load; loader.load = lambda n: fix_app() if n == "app" else (fix_app(), load0(n))[1]
p0 = loader.prepare; loader.prepare = lambda *a, **k: p0(sandbox=str(T/"sandbox"), allow_missing_groq=True)
scene = T/"scene1.jpg"; scene.write_bytes(b"stub"); t123.DEFAULT_SCENE = scene; t123.need_scene.__defaults__ = (scene,)
d0 = common.dataset
def dataset(n):
    d = d0(n)
    if n == "t1_plan.json": d["trials"] = [t for m in ("handsfree","touch") for t in [x for x in d["trials"] if x["input_mode"]==m][:2]]; d["ablation_pairs"] = d["ablation_pairs"][:1]
    if n == "t2_questions.json": q = d["questions"]; d["questions"] = [q[0], q[20], [x for x in q if x["category"]=="memory"][0]]
    if n == "t3_questions.json" and which == "t3": d["questions"] = d["questions"][:1]; d["combinations"] = [["en","ta"],["hi","en"]]
    if n == "t6_action_questions.json": u = d["utterances"]; d["utterances"] = [u[0], u[18]]
    return d
for m in (t123, t6, stimuli): m.dataset = dataset
loader.load_env()
if which == "t6":
    for q in dataset("t6_action_questions.json")["utterances"]: stimuli.synth(q["text"], q["question_id"], "Samar")
{"t1h": lambda: t123.t1("synthetic","handsfree"), "t1t": lambda: t123.t1("synthetic","touch"), "t1b": lambda: t123.t1b("synthetic"), "t2": lambda: (t123.t2(), t123.sheets(), t123.import_scores()),
 "t3": lambda: t123.t3("synthetic"), "t6": lambda: t6.primary("synthetic")}[which]()
for f in sorted(paths.RESULTS.glob("T*/*_raw.jsonl")):
    for l in f.read_text().splitlines():
        r = json.loads(l); print("ROW", r["trial_id"], r["status"], r.get("error_type"), "e2e", r.get("e2e_t0_t5_ms"), "asr", r.get("asr_transcript"), "| scene", r.get("scene_enabled"), r.get("scene_ms"), "|", r.get("actual_action"), r.get("context_transcript") or "")
sys.stdout.flush(); os._exit(0)
