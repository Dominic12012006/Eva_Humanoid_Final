"""T4 human clips by speaker, with latency counted from the end of speech. The raw latency counts from the end of the audio file, which includes
each clip's trailing silence. End of speech = last 10 ms frame within 20 dB of the clip's 95th-percentile level and 8 dB above its 10th.
For background-noise clips that estimate is less certain. Percentiles use numpy's linear interpolation."""
import collections, csv, json, pathlib, sys, wave
import numpy as np
R = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R))
def tail_ms(k):
    f = wave.open(str(R/f"recordings/human/{k}.wav")); r = f.getframerate(); x = np.frombuffer(f.readframes(f.getnframes()), np.int16)/32768; n = r//100
    e = 20*np.log10(np.sqrt((x[:len(x)//n*n].reshape(-1, n)**2).mean(1))+1e-6); on = np.where(e > max(np.percentile(e, 95)-20, np.percentile(e, 10)+8))[0]
    return (len(e)-1-on[-1])*10
G = collections.defaultdict(list)
for r in map(json.loads, open(R/"results/T4/t4_wake_word_raw.jsonl", encoding="utf-8")):
    if r["audio_source"] == "human":
        for s in ("all", r["speaker"]): G[r["configured_wake_word"], r["acoustic_condition"], s].append(r)
out = []
for (w, c, s), v in sorted(G.items()):
    l = [r["activation_latency_ms"]+tail_ms(r["trial_id"].split("human-")[1]) for r in v if r["actual_activation"]]
    out.append({"wake_word": w, "condition": c, "speaker": s, "trials": len(v), "detected": len(l), "detection_pct": round(100*len(l)/len(v), 1),
        **{f"latency_from_speech_end_{n}_ms": round(float(q), 1) if l else None for n, q in (("median", np.median(l)), ("p90", np.percentile(l, 90)), ("max", max(l)))}})
with open(R/"results/T4/t4_human_by_speaker.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
print(len(out), "rows")
