"""Recorded speech catalogue. recordings/human/<key>.wav (guided studio) or recordings/synthetic/<key>.wav (Murf).
The two are never mixed: every experiment takes one source and stores it in audio_source."""
import json, os, subprocess, wave
from .common import dataset
from .paths import RECORDINGS
LANGNAME = {"en": "English", "hi": "Hindi", "ta": "Tamil"}
VOICES = ["Anisha", "Samar", "Matthew", "Natalie", "Zion"]

def catalogue():
    """[(key, text, group)] for every utterance a person has to record."""
    items = [(f"{q['question_id']}_{l}", q["text"][l], f"questions-{LANGNAME[l]}") for l in ("en","hi","ta") for q in dataset("t3_questions.json")["questions"]]
    items += [(q["question_id"], q["text"], "actions") for q in dataset("t6_action_questions.json")["utterances"]]
    p = dataset("t4_plan.json")
    for cond in ("normal","noise"):
        for w in p["wake_words"]:
            for i in range(p[cond]): items.append((f"W_{w}_{cond}_{i+1:02}", p["carriers"][i%10].format(w.capitalize()), f"wake-{cond}"))
    return items
def path(source, key): return RECORDINGS/source/f"{key}.wav"
def missing(source, keys): return [k for k in keys if not path(source,k).exists()]

def record(speaker, group=None):
    """Guided terminal studio. Resumable: existing files are skipped."""
    out = RECORDINGS/"human"; out.mkdir(parents=True, exist_ok=True); man = out/"manifest.jsonl"
    todo = [x for x in catalogue() if (group is None or x[2].startswith(group)) and not path("human", x[0]).exists()]
    print(f"{len(todo)} utterances to record as speaker {speaker}. Enter = start/stop, r = redo, q = quit.")
    for i,(key,text,grp) in enumerate(todo,1):
        while True:
            if grp == "wake-noise": print("  (play TV / have people talking in the background)")
            if input(f"\n[{i}/{len(todo)}] ({grp}) Say:  {text}\n  Enter to start > ").strip()=="q": return
            tmp = str(path("human",key))+".part"
            p = subprocess.Popen(["arecord","-q","-f","S16_LE","-r","44100","-c","1","-t","wav",tmp]); input("  recording... Enter to stop > ")
            p.terminate(); p.wait(); subprocess.run(["aplay","-q",tmp])
            a = input("  Enter = keep, r = redo > ").strip()
            if a != "r":
                os.replace(tmp, path("human",key))
                with open(man,"a") as f: f.write(json.dumps({"key":key,"speaker":speaker,"text":text,"group":grp},ensure_ascii=False)+"\n")
                break
def reference(source, key, text):
    """What was said in a clip. Clips translated freely from an English prompt have no fixed script: a person who reads the language
    writes the spoken words in recordings/human/spoken_reference.json ({key: text}). Until then this stops, so WER never uses a wrong reference."""
    m = RECORDINGS/"human"/"manifest.jsonl"
    if source != "human" or not m.exists(): return text
    e = [r for r in map(json.loads, m.read_text("utf-8").splitlines()) if r["key"] == key]
    if not e or not e[-1].get("free_translation"): return text
    p = RECORDINGS/"human"/"spoken_reference.json"; t = (json.loads(p.read_text("utf-8")) if p.exists() else {}).get(key, "").strip()
    if not t: raise SystemExit(f"{key} was spoken freely from an English prompt. Write the words actually spoken in {p} first.")
    return t
def speaker_of(key):
    m = RECORDINGS/"human"/"manifest.jsonl"
    if m.exists():
        for l in reversed(m.read_text("utf-8").splitlines()):
            if json.loads(l)["key"]==key: return json.loads(l)["speaker"]
    return None

def synth(text, key, voice):
    """Synthetic utterance (diagnostics only)."""
    p = path("synthetic", key)
    if p.exists(): return p
    from murf import Murf, MurfRegion
    pcm = b"".join(Murf(api_key=os.environ["MURF_API_KEY"], region=MurfRegion.IN).text_to_speech.stream(text=text, voice_id=voice, model="FALCON", sample_rate=24000, format="PCM"))
    if len(pcm) < 4800: raise RuntimeError(f"no audio for {key} / {voice}")
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p),"wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    return p
