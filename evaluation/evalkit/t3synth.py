"""Supplementary Scribe diagnostic on SYNTHETIC speech: 45 utterances x {correct language_code, 'eng'}.
'eng' is what the hands-free path always sends (dashboard_listen_fin.py:211). Not a human-speech result."""
import time
from . import loader, metrics as m, stimuli
from .common import dataset, meta, snapshot
from .pipeline import LANG
from .store import Store
from .trace import TRACE
def run():
    import speech_recognition as sr
    loader.prepare(sandbox=str(stimuli.RECORDINGS.parent/"sandbox/t3s"), allow_missing_groq=True); v = loader.load("voice")
    from . import hooks; hooks.hook_print(v); store = Store("T3","t3_asr_synthetic_diagnostic_raw"); done = store.done(); snapshot("T3-synthetic")
    for q in dataset("t3_questions.json")["questions"]:
        for l in LANG:
            f = stimuli.synth(q["text"][l], f"{q['question_id']}_{l}", "Anisha")
            with sr.AudioFile(str(f)) as s: a = sr.Recognizer().record(s)
            for cond, code in (("correct_code", LANG[l][0]), ("forced_eng", "eng")):
                tid = f"T3S-{q['question_id']}-{l}-{cond}"
                if tid in done: continue
                TRACE.reset(); t = time.monotonic(); text = v.audio_to_text(a, code); ms = round((time.monotonic()-t)*1000,1); e = TRACE.find("prod_error")
                w, c = m.wer_counts(q["text"][l], text or ""), m.cer_counts(q["text"][l], text or "")
                store.add({**meta("T3-synthetic",tid),"question_id":q["question_id"],"input_language":l,"condition":cond,"asr_language_code":code,"audio_source":"synthetic (Murf Anisha)","asr_model":"scribe_v1","reference_transcript":q["text"][l],"asr_transcript":text,
                    "word_edits":w[0],"ref_words":w[1],"char_edits":c[0],"ref_chars":c[1],"asr_ms":ms,"audio_s":round(__import__("evalkit.audio",fromlist=["x"]).duration(f),2),"status":"success" if text else "failed","error_type":None if text else "asr_error","error_message":e and e["text"][:300]})
                print(tid, round(ms), text, flush=True)
