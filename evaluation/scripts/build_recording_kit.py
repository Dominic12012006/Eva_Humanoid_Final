"""Recording kit for three remote speakers. Each clip has exactly one owner. Wake phrases are split by index, so one person says the
same phrase with both wake words, in alternating order. Hindi and Tamil go to whoever is fluent.
Add "tamil" or "hindi" to build a kit with only those 15 sentences: build_recording_kit.py tamil
Add "english" after it to show the English sentence, for a fluent speaker who cannot read the script: build_recording_kit.py tamil english
"tamil latin" shows the exact Tamil sentences in English letters, so the reference transcript stays fixed.
"noise P3" builds EVA_P3_Noise_Kit.zip with only that person's background-noise clips."""
import json, pathlib, sys, zipfile
R = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R))
from evalkit.stimuli import catalogue
C = {k: (t, g) for k, t, g in catalogue()}; out = []; add = lambda k, p, g: out.append({"k": k, "t": C[k][0], "p": p, "g": g})
en = [k for k, v in C.items() if v[1] == "questions-English"]; ac = [k for k, v in C.items() if v[1] == "actions"]
[add(k, f"P{i%3+1}", "English question") for i, k in enumerate(en)]
[add(k, "hi", "Hindi question") for k, v in C.items() if v[1] == "questions-Hindi"]; [add(k, "ta", "Tamil question") for k, v in C.items() if v[1] == "questions-Tamil"]
[add(k, f"P{i%3+1}", "command") for i, k in enumerate(ac)]
for cond, n, g in (("normal", 50, "wake word, quiet room"), ("noise", 30, "wake word, background noise")):
    for i in range(n):
        for w in (("assistant", "eva") if (i//3) % 2 == 0 else ("eva", "assistant")): add(f"W_{w}_{cond}_{i+1:02}", f"P{i%3+1}", g)
assert len(out) == len(C) == len({x["k"] for x in out}); D = R/"recording_kit"
NOISE = sys.argv[2] if sys.argv[1:2] == ["noise"] else None; LATIN = sys.argv[1:] == ["tamil", "latin"]
ONLY = ("noise", "Noise") if NOISE else {"tamil": ("ta", "Tamil"), "hindi": ("hi", "Hindi")}.get(sys.argv[1].lower()) if len(sys.argv) > 1 else None
FREE = bool(ONLY) and sys.argv[2:] == ["english"]
assert len(sys.argv) == 1 or (ONLY and (FREE or LATIN or NOISE or len(sys.argv) == 2)), "use tamil or hindi, or nothing for the full kit"
if NOISE: out = [x for x in out if x["p"] == NOISE and x["k"].split("_")[2:3] == ["noise"]]
elif ONLY: out = [x for x in out if x["p"] == ONLY[0]]
ROM = json.loads((R/"datasets/t3_tamil_romanised.json").read_text("utf-8")) if LATIN else {}
if LATIN: out = [{**x, "ref": x["t"], "t": ROM[x["k"]], "en": C[x["k"][:-2]+"en"][0]} for x in out]
if FREE: out = [{**x, "t": C[x["k"][:-2]+"en"][0], "free": True} for x in out]
html = (D/"template.html").read_text("utf-8").replace("/*DATA*/", json.dumps(out, ensure_ascii=False).replace("</", "<\\/")).replace("/*ONLY*/", json.dumps(ONLY and ONLY[1])); PAGE = D/("EVA_Recorder_noise.html" if NOISE else "EVA_Recorder.html"); PAGE.write_text(html, "utf-8")
n = {p: sum(x["p"] == p for x in out) for p in ("P1", "P2", "P3", "hi", "ta")}
readme = f"""EVA VOICE RECORDINGS: HOW TO DO IT

You need a laptop and a quiet room. It takes about 25 to 40 minutes.

1. Unzip this folder first. Don't open the file from inside the ZIP.
2. Open EVA_Recorder.html in Chrome, Edge or Firefox.
3. Choose the person you were told: P1, P2 or P3. Tick Hindi or Tamil only if you were asked to.
4. Sit about 50 cm from the laptop. Use its own microphone, not Bluetooth earphones.
5. For each sentence: press Space, wait half a second, say it, wait half a second, press Space.
   It plays back. Press Enter to keep it, or Space to redo it.
6. The last clips need background noise. Turn on a TV or have people talking, and keep the volume the same.
   The noise must not contain the words "assistant" or "Eva".
7. Press "Download my recordings". Send the ZIP on WhatsApp with Attach > Document.
   Don't send voice notes.

You can stop and continue later in the same browser on the same laptop. Don't move or rename the file in between.

Clips: P1 {n['P1']}, P2 {n['P2']}, P3 {n['P3']}. Hindi adds {n['hi']}. Tamil adds {n['ta']}.

NO LAPTOP? Use a phone recorder app that saves WAV (or M4A). Record one file per sentence and name it with the code in
phone_backup/P1.txt, P2.txt, P3.txt, Hindi.txt or Tamil.txt, for example A01.wav. Tell the organiser your phone model,
and that you agree to your voice being sent to ElevenLabs and Google for speech recognition.
"""
if ONLY: readme = f"""EVA VOICE RECORDINGS, {ONLY[1].upper()} ONLY: HOW TO DO IT

You need a laptop and a quiet room. There are {len(out)} short sentences. It takes about 5 to 10 minutes.
Please record only if you speak {ONLY[1]} well.

1. Unzip this folder first. Don't open the file from inside the ZIP.
2. Open EVA_Recorder.html in Chrome, Edge, Firefox or Safari.
3. Choose the person you were told: P1, P2 or P3.
4. Sit about 50 cm from the laptop. Use its own microphone, not Bluetooth earphones.
5. For each sentence: press Space, wait half a second, say all of it, then press Space AFTER you have finished.
   Stay quiet until it plays back. Listen to the last word. Press Enter to keep it, or Space to redo it.
6. If a sentence sounds wrong, open "The wording sounds wrong", type it correctly, press Use, and say your version.
7. Press "Download my recordings". Send the ZIP on WhatsApp with Attach > Document. Don't send voice notes.

NO LAPTOP? Use a phone recorder app that saves WAV (or M4A). Record one file per sentence and name it with the code in
phone_backup/{ONLY[1]}.txt, for example {out[0]['k']}.wav. Tell the organiser your phone model, and that you agree to your
voice being sent to ElevenLabs and Google for speech recognition.
"""
if FREE:
    a, b = readme.index("5. For each"), readme.index("7. Press"); readme = readme[:a] + f"""5. Each sentence is shown in ENGLISH. Say it in {ONLY[1].upper()}, the way you would naturally ask it.
   Keep the full meaning, and say it as one question. Names such as SRM, City Union Bank and T P Ganesan stay as they are.
   Work out the {ONLY[1]} sentence before you start recording.
6. Press Space, wait half a second, say all of it, then press Space AFTER you have finished. Stay quiet until it plays back.
   Listen to the last word. Press Enter to keep it, or Space to redo it.
""" + readme[b:]
if LATIN:
    a, b = readme.index("5. For each"), readme.index("7. Press"); readme = readme[:a] + """5. The Tamil sentences are written in ENGLISH LETTERS, with the English meaning below. Say exactly the Tamil shown.
   Practise each one once before you record. If the Tamil is wrong, open "The wording sounds wrong", type it correctly in
   English letters, press Use, and say your version.
6. Press Space, wait half a second, say all of it, then press Space AFTER you have finished. Stay quiet until it plays back.
   Listen to the last word. Press Enter to keep it, or Space to redo it.
""" + readme[b:]
if NOISE: readme = f"""EVA VOICE RECORDINGS, {NOISE}, BACKGROUND NOISE ONLY

There are {len(out)} short sentences. It takes about 5 minutes. Use the same laptop as last time.

1. Unzip this folder first. Don't open the file from inside the ZIP.
2. Turn on a TV, or have people talking, 1 to 2 metres away at normal conversation volume. Keep it on, at the same volume,
   for ALL the clips. It must not say "assistant" or "Eva".
3. Open EVA_Recorder.html in Chrome, Edge or Firefox. Sit about 50 cm from the laptop, as before.
4. For each sentence: press Space, wait half a second, say it, then press Space after you have finished.
   It plays back, and you should hear the noise behind your voice. Press Enter to keep it, or Space to redo it.
5. Press "Download my recordings". Send the ZIP on WhatsApp with Attach > Document. Don't send voice notes.
"""
Z = R/(f"EVA_{NOISE}_Noise_Kit.zip" if NOISE else "EVA_Recording_Kit.zip")
with zipfile.ZipFile(Z, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("EVA_Recording_Kit/READ_ME_FIRST.txt", readme.replace("\n", "\r\n")); z.write(PAGE, "EVA_Recording_Kit/EVA_Recorder.html")
    for p, f in () if NOISE else (ONLY,) if ONLY else (("P1",)*2, ("P2",)*2, ("P3",)*2, ("hi", "Hindi"), ("ta", "Tamil")):
        z.writestr(f"EVA_Recording_Kit/phone_backup/{f}.txt", "\ufeff"+"\r\n".join(f"{x['k']}\t{x['t']}\t({x.get('en') or x['g']})" for x in out if x["p"] == p))
print(Z, n, "total", len(out))
