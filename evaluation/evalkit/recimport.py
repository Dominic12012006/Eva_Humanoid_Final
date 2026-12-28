"""Import clips from the recording kit (EVA_recordings_P*.zip) or a folder/ZIP of phone files named by clip code. Existing clips are never overwritten."""
import json, os, pathlib, subprocess, tempfile, wave, zipfile
import numpy as np
from .paths import RECORDINGS
from .stimuli import catalogue, path
def level(p):
    with wave.open(str(p)) as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2, "not 16-bit mono"
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)/32768; r = w.getframerate()
    d = len(x)/r; pk = float(abs(x).max()) if len(x) else 0
    return {"seconds": round(d, 2), "peak": round(pk, 3), "rate": r}, ("distorted" if (abs(x) >= .99).sum() > 3 else "too quiet" if pk < .03 else "too short" if d < .7 else "too long" if d > 15 else None)
def run(files, speaker=None, device=None):
    C = {k: (t, g) for k, t, g in catalogue()}; out = RECORDINGS/"human"; out.mkdir(parents=True, exist_ok=True); done, bad, dup, unknown, words, free = [], [], [], [], [], []
    files = sorted(map(pathlib.Path, files)); have = {f: {pathlib.PurePosixPath(n).stem for n in zipfile.ZipFile(f).namelist() if n.endswith(".wav")} for f in files if f.is_file()}
    multi = [k for k in C if sum(k in v for v in have.values()) > 1]; pick, extra = {}, {}
    for i, k in enumerate(multi):                                    # several speakers sent the same clip: take turns, fixed before any scoring
        s = [f for f in files if k in have.get(f, ())]; pick[k] = s[i % len(s)]
    for src in files:
        with tempfile.TemporaryDirectory() as td:
            man = {}
            if src.is_dir(): loose = [p for p in src.rglob("*") if p.is_file()]
            else:
                loose = []
                with zipfile.ZipFile(src) as z:
                    for i in z.infolist():
                        n = pathlib.PurePosixPath(i.filename).name          # folder parts are dropped, so nothing is written outside td
                        if i.is_dir() or not n or i.file_size > 60e6: continue
                        (pathlib.Path(td)/n).write_bytes(z.read(i)); loose.append(pathlib.Path(td)/n)
            for p in loose:
                if p.name == "manifest.json": man = json.loads(p.read_text("utf-8"))
            who, dev = man.get("speaker") or speaker, man.get("device") or device
            if not who: raise SystemExit(f"{src.name}: no speaker recorded. Add --speaker P1 --device 'phone model' (only if they agreed to the use of their voice).")
            info = {c["key"]: c for c in man.get("clips", [])}
            for p in sorted(loose):
                k = p.stem
                if p.name == "manifest.json": continue
                if k not in C: unknown.append(p.name); continue
                if k in pick and pick[k] != src: extra.setdefault(src.name, []).append(k); continue
                rj = RECORDINGS/"rejected"/f"{k}.wav"
                if rj.exists() and rj.read_bytes() == p.read_bytes(): bad.append((k, "rejected earlier, see recordings/rejected")); continue
                if path("human", k).exists(): dup.append(k); continue
                t = out/f"{k}.wav.part"
                if man: t.write_bytes(p.read_bytes())
                else: subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-ac", "1", "-c:a", "pcm_s16le", "-f", "wav", str(t)], check=True)
                try: lv, issue = level(t)
                except Exception as e: t.unlink(); bad.append((k, f"unreadable: {e}")); continue
                if issue: t.unlink(); bad.append((k, issue)); continue
                os.replace(t, path("human", k)); c = info.get(k, {}); done.append(k)
                if c.get("free_translation"): free.append(k)
                if c.get("suggested"): words.append((k, C[k][0], c["text"]))
                with open(out/"manifest.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps({"key": k, "speaker": who, "text": c.get("text", C[k][0]), "group": C[k][1], "free_translation": bool(c.get("free_translation")), "device": dev, "source": "kit" if man else "phone:"+p.suffix, **lv}, ensure_ascii=False)+"\n")
    miss = [k for k in C if not path("human", k).exists()]
    print(f"Imported {len(done)}. Total {len(C)-len(miss)}/{len(C)}, missing {len(miss)}.")
    if extra: print("Recorded by several speakers, so split evenly in turn. Not used, still in the ZIPs:", *(f"\n  {n}: {len(v)} clips" for n, v in extra.items()))
    if bad: print("Not imported, please re-record:", *(f"\n  {k}: {w}  ({C[k][0]})" for k, w in bad))
    if dup: print("Already had, kept the first:", ", ".join(dup))
    if unknown: print("File name is not a clip code:", ", ".join(unknown))
    if free: print(f"{len(free)} clips were spoken freely from English prompts. Someone who reads the language must write the spoken words in recordings/human/spoken_reference.json before T1 or T3.")
    if words: print("WORDING CHANGED: update the reference text in datasets/t3_questions.json before running T1 or T3:", *(f"\n  {k}: {a}  ->  {b}" for k, a, b in words))
    if miss: print("Missing:", ", ".join(miss[:40])+(" ..." if len(miss) > 40 else ""))
