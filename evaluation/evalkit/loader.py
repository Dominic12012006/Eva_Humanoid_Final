"""Import the unmodified production modules, applying a closed list of in-memory substitutions.

Nothing on disk is changed. Every substitution must match its expected number of times or the
import fails, so if production code drifts the harness refuses to run instead of guessing.
applied() returns the substitutions and SHA-256 of each source file for the configuration snapshot."""
import hashlib, importlib.abc, importlib.util, os, shutil, sys, types
from .paths import BACKEND, REPO, SANDBOX

PKG = "eva_prod"
P = "/home/eva/Desktop/dominic/Eva-main/backend/"
S = str(SANDBOX) + "/"
GROQ_SUBSTITUTE = "openai/gpt-oss-120b"
ANSWER_SUBSTITUTE = "gemini-2.5-flash-lite"
_applied, _hashes = [], {}

def rules(wake_word):
    """file -> [(old, new, expected count, reason)]"""
    r = {
        "database.py": [(P, S, 1, "robot path -> sandbox DB (production DB untouched)")],
        "app.py": [
            ("/home/eva/Siddhant/Face_Recognition/eva_face/saved_frame.jpg", S + "saved_frame.jpg", 1,
             "robot path of the scene frame -> sandbox"),
            ('\nprint(call_llm_norm("hey"))', "\n", 1, "import-time warm-up query removed (one billed call, not part of a query)"),
            ('model="gemini-2.5-flash"', f'model="{ANSWER_SUBSTITUTE}"', 1,
             "ALTERNATIVE CONFIGURATION, chosen by the researcher 2026-12-27: Search grounding on gemini-2.5-flash needs billing"),
            ('model="llama-3.3-70b-versatile"', f'model="{GROQ_SUBSTITUTE}"', 4,
             "ALTERNATIVE CONFIGURATION, approved by the researcher 2026-12-27: Groq retired the deployed model on 2026-08-16"),
        ],
        "dashboard_listen_fin.py": [
            (P, S, 7, "robot paths -> sandbox"),
            ("\nros_thread.start()\nstart_listening()\n", "\nros_thread.start()\n", 1,
             "module-level blocking loop; the harness calls start_listening() itself"),
        ],
        "main.py": [
            (P, S, 3, "robot paths -> sandbox"),
            ("sr.Microphone(device_index=mic_index)", "sr.Microphone()", 1, "mic index 25 does not exist on the laptop"),
            ("\nstart_voice_assistant()\n\n@app.get", "\n\n@app.get", 1,
             "landing-page wake listener not started: the dashboard page is what issues touch queries"),
        ],
        "background.py": [("sr.Microphone(device_index=mic_index)", "sr.Microphone()", 1, "mic index 25 does not exist on the laptop")],
    }
    if wake_word != "assistant":
        r["dashboard_listen_fin.py"].append(
            ('if "assistant" in prompt.lower():', f'if "{wake_word}" in prompt.lower():', 1,
             f"T4-B only: hard-coded wake word -> {wake_word}"))
    return r

class _Loader(importlib.abc.SourceLoader):
    def __init__(self, path, subs):
        self.path, self.subs = path, subs
    def get_filename(self, fullname): return str(self.path)
    def get_data(self, path): return self.path.read_bytes()
    def path_stats(self, path): raise OSError      # no bytecode cache
    def source_to_code(self, data, path, *, _optimization=-1):
        _hashes[self.path.name] = hashlib.sha256(data).hexdigest()
        text = data.decode("utf-8")
        for old, new, n, why in self.subs:
            got = text.count(old)
            if got != n:
                raise RuntimeError(f"{self.path.name}: expected {n}x {old!r}, found {got}")
            text = text.replace(old, new)
            _applied.append({"file": self.path.name, "old": old.strip(), "new": new.strip(), "count": n, "reason": why})
        return compile(text, path, "exec", dont_inherit=True)

class _Finder(importlib.abc.MetaPathFinder):
    def __init__(self, wake_word): self.rules = rules(wake_word)
    def find_spec(self, name, path=None, target=None):
        if not name.startswith(PKG + "."): return None
        f = BACKEND / (name.split(".", 1)[1] + ".py")
        if not f.exists(): return None
        return importlib.util.spec_from_file_location(name, f, loader=_Loader(f, self.rules.get(f.name, [])))

ALIASES = {"elevenapi": ("elevenapi", "ELEVENLABS_API_KEY"), "googleapi": ("googleapi", "GEMINI_API_KEY"),
           "groq_api": ("groq_api", "GROQ_API_KEY"), "MURF_API_KEY": ("MURF_API_KEY",), "hf_token": ("hf_token", "HF_TOKEN")}

def load_env():
    """Map .env names to the names the production code reads. Returns {name: present}."""
    from dotenv import dotenv_values
    v = {**dotenv_values(REPO / ".env"), **os.environ}
    for n in ["GROQ_API_KEY", "OPENROUTER_API_KEY"]+[f"GROQ_API_KEY{i}" for i in range(1, 10)]:
        if v.get(n): os.environ[n] = v[n].strip()
    out = {}
    for want, names in ALIASES.items():
        val = next((v[n].strip() for n in names if v.get(n) and v[n].strip()), None)
        if val: os.environ[want] = val
        out[want] = bool(val)
    return out

def prepare(wake_word="assistant", sandbox=None, allow_missing_groq=False):
    global S
    """Call once per process before load()."""
    if sandbox: S = str(sandbox) + "/"
    os.makedirs(S, exist_ok=True)
    os.environ.setdefault("ROS_DOMAIN_ID", "77"); os.environ["ROS_LOCALHOST_ONLY"] = "1"
    keys = load_env()
    if not keys["groq_api"]:
        if not allow_missing_groq:
            raise SystemExit("BLOCKED: groq_api is not set. The deployed classifier and summarizer run on Groq "
                             "(app.py:96,182,232). Add groq_api=... to .env. No substitute model will be used.")
        os.environ["groq_api"] = "not-configured"    # lets the module import; any call fails with 401
    for name, default in (("language.txt", "eng"), ("eva_state.txt", "Done")):
        with open(S + name, "w") as f: f.write(default)
    for name in ("pending_place.txt",):
        if os.path.exists(S + name): os.remove(S + name)
    pkg = types.ModuleType(PKG); pkg.__path__ = [str(BACKEND)]; sys.modules[PKG] = pkg
    sys.meta_path.insert(0, _Finder(wake_word))
    return keys

def load(name):
    return importlib.import_module(f"{PKG}.{name}")

def applied():
    return {"source_sha256": dict(_hashes), "substitutions": list(_applied)}

def set_scene(path):
    shutil.copyfile(path, S + "saved_frame.jpg")

def set_language(code):
    with open(S + "language.txt", "w") as f: f.write(code)

def sandbox_file(name):
    try:
        with open(S + name) as f: return f.read()
    except FileNotFoundError: return None
