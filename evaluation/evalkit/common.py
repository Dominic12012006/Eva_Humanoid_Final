import json, os, platform, subprocess, uuid
from . import backends, loader
from .paths import DATASETS, REPO, RESULTS, ROOT
from .trace import TRACE, utc

CONFIG = json.loads((ROOT/"configs/deployment.json").read_text())
RUN_ID = f"{utc()[:19].replace(':','').replace('-','')}-{uuid.uuid4().hex[:6]}"
def sh(*c):
    try: return subprocess.run(c, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception: return None
COMMIT = sh("git", "-C", str(REPO), "rev-parse", "HEAD")
def dataset(n): return json.loads((DATASETS/n).read_text("utf-8"))
def meta(exp, trial_id, **k):
    return {"experiment_id": exp, "run_id": RUN_ID, "trial_id": trial_id, "git_commit": COMMIT,
            "configuration_id": backends.CONFIG_ID, "timestamp_utc": utc(), "session_id": RUN_ID, "classifier_model": loader.GROQ_SUBSTITUTE, "summarizer_model": loader.GROQ_SUBSTITUTE, "asr_model": "scribe_v1", "tts_model": "murf-FALCON/Anisha", "load_avg_1m": round(os.getloadavg()[0],1), **k}
def save_events(exp, trial_id):
    """Event-level log, one file per experiment; monotonic nanoseconds plus UTC."""
    p = RESULTS/exp/"events.jsonl"; p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        for e in list(TRACE.events): f.write(json.dumps({"trial_id": trial_id, "run_id": RUN_ID, **e}, ensure_ascii=False, default=str)+"\n")
def snapshot(exp, extra=None):
    import importlib.metadata as im, psutil
    d = {"run_id": RUN_ID, "experiment_id": exp, "started_utc": utc(), "git_commit": COMMIT,
         "git_branch": sh("git","-C",str(REPO),"branch","--show-current"), "git_status": sh("git","-C",str(REPO),"status","--porcelain"),
         "os": sh("lsb_release","-ds"), "kernel": platform.release(), "python": platform.python_version(),
         "cpu": (sh("sh","-c","lscpu | grep 'Model name'") or "").split(":")[-1].strip(), "cpu_threads": os.cpu_count(),
         "ram_gb": round(psutil.virtual_memory().total/2**30,1), "swap_used_gb": round(psutil.swap_memory().used/2**30,1),
         "gpu": sh("sh","-c","lspci | grep -iE 'vga|3d'"), "microphone": sh("pactl","get-default-source"), "speaker": sh("pactl","get-default-sink"),
         "webcam": sh("sh","-c","v4l2-ctl --list-devices 2>/dev/null | head -1"), "connection": sh("nmcli","-t","-f","TYPE,STATE","device"),
         "configuration": {**CONFIG, "configuration_id": backends.CONFIG_ID, "answer_model_used": backends.MODELS[backends.NAME], "search_tool_used": backends.SEARCH, "scene_model_used": backends.SCENE_MODEL, "groq_sdk_retries": 0}, "production_modules": loader.applied(), "extra": extra or {},
         "packages": {x.metadata["Name"]: x.version for x in im.distributions() if x.metadata["Name"]}}
    p = RESULTS/"environment"/f"{exp}_{RUN_ID}.json"; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1, ensure_ascii=False)); return p
