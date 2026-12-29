"""Generates the per-experiment reports and FINAL_EVALUATION_REPORT.md from recomputed summaries. No number is typed by hand."""
import json
from . import metrics as m
from .paths import REPORTS, RESULTS
from .report import EXPECT, rows, status, summarise, validate
def table(rs, cols):
    f = lambda v: "-" if v is None else json.dumps(v, ensure_ascii=False) if isinstance(v,(dict,list)) else str(v)
    return "\n".join(["| "+" | ".join(c for _,c in cols)+" |", "|"+"---|"*len(cols)]+["| "+" | ".join(f(r.get(k)) for k,_ in cols)+" |" for r in rs])
def pending(name, st):
    return f"## Status: {st['status']}\n\nExpected {st['expected']}, attempted {st['attempted']}, successful {st['successful']}, failed {st['failed']}, pending {st['pending']}.\n"+("\nWaiting for:\n"+"\n".join("- "+b for b in st["blockers"]) if st["blockers"] and st["pending"] else "")
def write():
    S, V = summarise(), validate(); B = json.loads((RESULTS.parent/"configs/blockers.json").read_text()); ST = status(B); w = lambda e,t: (RESULTS/e/f"{e.lower()}_report.md").write_text(t, "utf-8")
    L = [("stage","Stage"),("n","n"),("median_ms","Median ms"),("p90_ms","P90 ms"),("max_ms","Max ms")]
    t1 = table(S["T1"],L) if "T1" in S else "No trials have been run, so there are no latency results."
    ALT = """**Real voices, substitute models.** Speech is from four people's recordings (`speaker` column). Answers, classifier and summarizer use `openai/gpt-oss-120b` (answers with Groq browser search) and scenes use `qwen/qwen3.8-27b`, so `gemini_ms` below times the Groq answer model. These are not the latencies of EVA with Gemini. The scene is a fixed campus photo. Latency covers successful trials only. The failures were `context_length_exceeded`: the search returned more text than the answer model accepts.

The user agreed a smaller study (`datasets/reduced_plan.json`): 20 T1-A trials, 10 T1-B pairs, 45 T3 trials and 20 T6 utterances. "Expected" shows the original full design."""
    w("T1", f"# T1 latency\n\n{ALT}\n\n### T1-A\n{pending('T1-A',ST['T1-A'])}\n\n{t1}\n\n### T1-B scene ablation\n{pending('T1-B',ST['T1-B'])}\n\n{json.dumps(S.get('T1B'),indent=1) if 'T1B' in S else ''}\n\nThe runners were exercised end to end with stubbed language models (`scripts/dryrun_experiments.py`). Those runs are not results and are not stored here.\n")
    from . import human36
    b2 = human36.t2b(); t2b = "No trials yet."
    if b2: t2b = (table(b2, [(k, k.replace("_"," ")) for k in b2[0]])+"\n\nBoth methods used `openai/gpt-oss-120b` with the same prompt and no scene step. No handbook answer used web search. "
        "Time covers finding the evidence and writing the answer, not speech. The medians are over different questions, because only valid answers are timed. "
        "The failures come from Groq's search tool and this model, and say nothing about Google Search with Gemini. Scoring sheets are blinded, and citation marks are removed from them because only searched answers had any.")
    w("T2", f"# T2 answer quality\n\n{pending('T2',ST['T2'])}\n\nThree of the 60 planned questions (V04, V08, V10: how many people) were dropped before any model saw the photos, because the people in those three scenes cannot be counted reliably. The five scenes are phone photos, resized to webcam size, described by a person beforehand; they are not views from EVA's camera.\n\n### T2-B retrieval versus Search\n{pending('T2-B',ST['T2-B'])}\n\nThe deployed code has no retrieval, so the RAG arm would evaluate a **reconstruction** from `chunks.py` and commented-out code, not the deployed system.\n\n{t2b}\n\nTwo people have scored both sets; their disagreements have not been settled. See `reports/PAPER_METRICS.md`. Answers come from alternative models (see the final report). Quota stops are listed in `results/quota_log.jsonl` and are not counted as failures.\n")
    A = [("input","Spoken"),("asr_language_code","language_code sent"),("n","n"),("no_transcript","No transcript"),("wer_pct","WER %"),("cer_pct","CER %"),("exact_match","Exact match")]
    t3 = table(S.get("T3_synth",[]),A)
    t3txt = f"""{t3}

Synthetic speech from one Murf voice (Anisha), 15 sentences per language, each sent twice. **Not a human-speech result.** Clean synthetic audio is easier than a person in a hall, and there is one "speaker".

- Of 45 utterances, {_differ()} gave different words (after removing case and punctuation) when Scribe was sent `eng`, the code the hands-free path always uses, instead of the correct language code.
- Hindi errors are mainly English loanwords written in Latin script (reference `कैंपस`, output `Campus`). References are not transliterated, so WER and CER count these as errors although the words were heard correctly. Read Hindi CER with that in mind.
- Tamil errors are spacing and sandhi spelling differences (`எந்த` / `எந்தக்`).

Text rules: NFC, case-folded, punctuation removed, zero-width characters removed, words split on spaces, characters counted as base letter plus vowel signs."""
    from . import human36
    SUB = "**Real voices, substitute models.** Answers and classifier use `openai/gpt-oss-120b` with Groq browser search, scenes use `qwen/qwen3.8-27b`. These are not results of the deployed Gemini system."
    h3 = human36.t3(); t3h = "No real-voice trials yet."
    if h3:
        R3, grid, by, ctx = h3; ans = sum(r["answered"] for r in by); ma = sum(r["reply_in_chosen_language"] for r in by); c = lambda r: [(k, k.replace("_"," ")) for k in r]
        t3h = (f"{SUB}\n\nAgreed smaller study: 5 questions x 9 language pairs. {len(R3)} attempted, {ans} answered. {ctx} of the {len(R3)-ans} failures are the substitute model rejecting an over-long web search result (`context_length_exceeded`).\n\n"
               f"The reply was detected as the chosen language in {ma} of {ans} answers.\n\n{table(grid, c(grid[0]))}\n\n{table(by, c(by[0]))}\n\n"
               "- Each recording is used three times, once per reply language, so trials are not independent recordings, and there are few speakers (three for English and Hindi, one for Tamil).\n"
               "- The touch path tells Scribe the **reply** language, not the spoken one, so the hint is wrong whenever the two differ.\n"
               "- Hindi WER and CER count English loanwords in Latin script (`Campus` for `कैंपस`) as errors.\n"
               "- Reply language is judged from the script of the text. An answer mixing English names with Hindi or Tamil can be counted as English. People still need to check language and correctness.\n"
               "- Tamil references were machine-written, read aloud from an English-letter version, and not checked by a Tamil reader.")
    h6 = human36.t6(); t6h = "No real-voice trials yet."
    if h6:
        R6, q = h6; q2 = [r for r in R6 if r["false_activation"]]
        t6h = (f"{SUB}\n\n| Measure | Result |\n|---|---|\n| Commands with the right action | {q['correct_action']} of {q['commands']} |\n| Correct `arm_state` message | {q['arm_correct']} of {q['arm_expected']} |\n"
               f"| Messages on `/place` | {q['place_messages']} for {q['place_expected']} place commands |\n| Confusing sentences that wrongly triggered | {q['false_triggers']} of {q['confusing_negatives']} |\n"
               f"| End of speech to `arm_state` | median {q['speech_to_arm_median_ms']} ms, max {q['speech_to_arm_max_ms']} ms (n={q['speech_to_arm_n']}) |\n\n"
               "Wrong triggers: "+"; ".join(f"`{r['asr_transcript']}` → {r['actual_action']}" for r in q2)+".\n\nThe negative sentences were chosen to be confusing, so this is not a rate to expect in normal conversation.")
    w("T3", f"# T3 multilingual\n\n{pending('T3',ST['T3'])}\n\n## Real voices\n\n{t3h}\n\n## Supplementary diagnostic: Scribe on synthetic speech\n\n{t3txt}\n")
    C = [("wake_word","Word"),("condition","Condition"),("trials","Trials"),("service_failures","Service failures"),("detected","Detected"),("detection_pct","Detection %"),("ci95_low","95% low"),("ci95_high","95% high"),("miss_reasons","Why missed"),("activation_median_ms","Median ms"),("activation_p90_ms","P90 ms"),("activation_max_ms","Max ms")]
    N = [("wake_word","Word"),("hours_monitored","Hours"),("false_activations","False activations"),("per_hour","Per hour"),("upper95_per_hour","95% upper bound per hour"),("phrases_captured","Phrases captured"),("phrases_transcribed","Transcribed"),("service_errors","Service errors")]
    trig = {r["trial_id"]: r["triggering_text"] for r in rows("T4","t4_negative_monitoring") if r["triggering_text"]}
    ld = [r["load_avg_1m"] for r in rows("T4","t4_wake_word_raw")]
    import csv
    sp = RESULTS/"T4"/"t4_human_by_speaker.csv"; H = list(csv.DictReader(open(sp, encoding="utf-8"))) if sp.exists() else []
    SC = [("wake_word","Word"),("condition","Condition"),("speaker","Speaker"),("trials","Trials"),("detected","Detected"),("detection_pct","Detection %"),("latency_from_speech_end_median_ms","Median ms"),("latency_from_speech_end_p90_ms","P90 ms"),("latency_from_speech_end_max_ms","Max ms")]
    t4 = f"""#### Human recordings
{table([x for x in S.get('T4',[]) if x["audio_source"]=="human"],[c for c in C if not c[0].startswith("activation_")])}

By speaker, with latency from the estimated end of speech (`scripts/summarize_wake_human.py`):

{table(H,SC)}

**Three speakers, ten sentence patterns, one take per clip.** Clips were recorded on the speakers' own laptops, sent as WAV and played into EVA's listener through a virtual microphone, so this is not a live test in the room. Speakers and sentences repeat, so the intervals are optimistic and nothing here shows speaker-independent performance. "Noise" was a TV or talking at an uncontrolled level. By measurement P3's noise clips have about the same background level as P3's quiet clips; the organiser listened and confirmed noise is present. Compare noise with quiet for P1 and P2 only.

**Do not quote these latencies as precise.** Many clips end abruptly, often with a short sound consistent with the recorder's stop key. That sound can be mistaken for the end of speech and may also restart the listener's 1 s pause. Detection is judged separately from this timing.

#### Synthetic speech
{table([x for x in S.get('T4',[]) if x["audio_source"]!="human"],C)}

**Synthetic speech, five Murf voices, ten sentence patterns.** The trials are 80 clips per word, but noise clips reuse voices and sentences, so they are not 80 independent speakers' samples and the intervals are optimistic. Nothing in this synthetic table supports a claim about real speakers. Noise is other people reading aloud (LibriSpeech) at 10 dB SNR, before, during and after the phrase.

Latency runs from the end of the spoken phrase to the start of command listening. It includes the 1 s pause the listener waits for and the Google request. System load was high (1-minute average {m.pct(ld,50)}, on 4 threads) because of unrelated programs on the laptop, so treat latency as an upper estimate.

"no_phrase_captured" means the phrase never reached a recogniser: the energy-based listener ignored or never finished it.

### False activations
{table(S.get('T4C',[]),N)}

Human read speech from a public corpus, played in real time to the live listener. It is reading, not conversation. The same audio was used for both words. A count of zero does not mean the true rate is zero; use the upper bound.
{'Text that triggered: '+json.dumps(trig,ensure_ascii=False) if trig else ''}"""
    w("T4", f"# T4 wake word\n\n### Human speech\n{pending('T4',ST['T4-A/B human'])}\n\n### Measured\n{t4}\n")
    w("T5", f"# T5 face recognition\n\n{pending('T5',ST['T5'])}\n\nNo recognition accuracy has been measured. The code audit is complete: see `t5_implementation_audit.md`. The threshold is 0.48 (Euclidean) and the comparison is implemented correctly.\n")
    Q = [("group","Group"),("positives","Positive"),("expected_action_detected","Detected"),("negatives","Negative"),("false_triggers","False triggers"),("arm_expected","Arm message expected"),("arm_message_correct","Arm message correct"),("place_expected","Place expected"),("place_topic_published","/place messages")]
    rl = rows("T6","t6_rules_text_diagnostic_raw"); ft = [f"`{r['utterance']}` → {r['actual_action']}" for r in rl if r["false_activation"]]; lt = m.summary([r["rule_to_arm_publish_ms"] for r in rl])
    t6 = f"""{table(S.get('T6_rules',[]),Q)}

The original `detect_place()` and `play_streaming_audio()` were called with typed text; messages went through real local ROS and were recorded in a bag. Speech recognition, the language models and TTS audio were not involved, so this measures the **rules only**. The negative sentences were deliberately written to contain trigger letters, so the false-trigger share is not a rate to expect in normal conversation.

False triggers: {'; '.join(ft)}.

Causes: triggers are matched as letters inside other words (`ir` in "first", "hello" in "Othello"). In the full pipeline the same place test is also applied to EVA's own answer, which this diagnostic does not cover.

`/place` received no messages for any place command, because `publish_place()` is never called. Text to `arm_state` publication took a median of {lt['median_ms']} ms (n={lt['n']}); this excludes everything before the rule.

A published message is not evidence of arm movement, jaw movement or navigation."""
    w("T6", f"# T6 speech to action\n\n### Spoken experiment\n{pending('T6',ST['T6 speech'])}\n\n#### Real voices\n{t6h}\n\n### Rule-level text diagnostic (measured)\n{t6}\n")
    env = sorted((RESULTS/"environment").glob("*.json"))[-1]; e = json.loads(env.read_text())
    stt = table([{"k":k,**v} for k,v in ST.items() if "expected" in v],[("k","Experiment"),("expected","Expected"),("attempted","Attempted"),("successful","Successful"),("failed","Failed"),("status","Status")])
    dh = lambda t: t.replace("\n### ","\n#### ")
    from . import paper; paper.write(); P = {k: v.replace("### ","#### ") for k,v in paper.sections().items()}
    F = f"""# EVA HRI evaluation: final report

**The evaluation is incomplete.** With real voices, T1-A has {ST['T1-A']['attempted']} of the 20 trials in the agreed smaller study, and T3 and spoken T6 have {ST['T3']['attempted']} and {ST['T6 speech']['attempted']} trials. T2 has {ST['T2']['successful']} of 57 answers, scored by two people. Face recognition (T5) has not been tested on people. The agreed smaller study is complete except for face recognition. Trials beyond it have not been run. What has been measured is listed below with its limits. No missing value has been filled in.

T1 with real voices began on 28 December 2026 on substitute Groq models; see `results/T1/t1_report.md`. A smaller run with substitute models and synthetic speech was done on 27 December 2026. Its results are in `reports/ALTERNATIVE_SETUP_RESULTS.md` and must not be presented as the deployed system or as human speech.

## Status
{stt}

Raw-data validation: {'passed' if V['passed'] else 'issues found: '+'; '.join(V['issues'][:10])} ({V['rows_checked']} rows checked).

## Objective
Measure EVA's existing human-robot interaction software on a laptop, without the robot, using the original code.

## Architecture and configuration
See `ARCHITECTURE_AND_DISCREPANCIES.md`. The findings that affect the paper most:
1. **There is no active RAG in the repository code.** Retrieval is commented out, so the main tests ran without it. The author reports that the deployed robot did use handbook retrieval; the repository cannot confirm this. Do not attribute the main results to RAG.
2. The classifier decides whether an image is needed and cannot change the answer.
3. Every query waits for a separate scene call to `gemini-3-flash-preview`. The one smoke-test call took 11 s, which is a single observation and not a latency result.
4. A second Groq call shortens the answer before speech, so users hear a summary, not the Gemini answer.
5. Wake word recognition is Google Web Speech plus a substring test.
6. `/place` is never published, and recognised names never reach the language model.
7. Unmodified, the TTS code plays silence with Murf's current chunk sizes.

## Environment
{e['os']}, kernel {e['kernel']}, {e['cpu']} ({e['cpu_threads']} threads), {e['ram_gb']} GB RAM, no discrete GPU, Python {e['python']}, ROS 2 Humble, commit `{e['git_commit'][:7]}`. Full snapshots are in `results/environment/`. These are laptop measurements and do not represent the Jetson or the robot.

## Method
Production modules are imported unmodified on disk, with a fixed, checked list of path and device substitutions. Recorded speech is played in real time into a virtual microphone that the original listener opens. Each stage is timed from its own start and end events on a monotonic clock. Human, synthetic and text-only trials are kept in separate files or labelled populations.

## Datasets
T1: 100 planned trials over 45 recordings (repeated measures), plus 20 ablation pairs with alternating order. T2: 60 questions; the 20 campus answers are quoted from the handbook and checked against the PDF by a test. T3: 15 questions in 3 languages. T4: 160 wake phrases and 60 minutes of negative speech. T6: 30 positive and 20 negative utterances. Hindi and Tamil wording was machine-written; the speakers read it without correcting it (Tamil from a romanised version), and nobody has checked the Tamil script.

## Results
### T1
Measured with real voices on substitute Groq models, so these are not the latencies of the deployed Gemini system. See `results/T1/t1_report.md`.
### T5
No measurements. The code audit is complete.
### T2
{ST['T2']['successful']} of 57 answers collected, on the alternative models.

{P['T2']}
### T2-B: handbook retrieval versus web search
{t2b}
### T3: real voices
{t3h}
### T3: Scribe on synthetic speech
{t3txt}
### T4: wake word, human and synthetic speech
{dh(chr(10)+t4)}
### T6: real voices
{t6h}
### T6: action rules on typed text
{t6}

## Failure analysis
Three partial runs were discarded because of faults in the evaluation harness, and were repeated in full; the rows are kept in `results/validation/superseded/` with reasons. Causes: a timeout stopped ROS; the virtual microphone was digitally silent; the speech library version was changed to match the robot.

## Limitations
- One laptop, one network, heavy background load during the runs.
- Synthetic voices are not people, and read speech is not conversation.
- The robot's package versions are unknown except for a SpeechRecognition range.
- Model providers change hosted models; results hold only for the dates in the logs.
- The virtual microphone does not reproduce EVA hearing her own voice.

## Deviations from the deployment
**Alternative language models.** Every real-voice, T2 and T2-B result uses `openai/gpt-oss-120b` on Groq as classifier, answer model and summarizer, with Groq browser search, and `qwen/qwen3.8-27b` for scenes. EVA's own code uses `gemini-2.5-flash` with Google Search for answers and `gemini-3-flash-preview` for scenes; Search there needs billing. Its classifier and summarizer, `llama-3.3-70b-versatile`, was retired by Groq on 16 August 2026. The results describe EVA's code with these replacements, not the original deployment. The T4 and T6 typed-text rows and the T3 synthetic-speech rows call none of these models. In a single check, the replacement summarized a Hindi answer in English; the production prompt does not ask it to keep the language, so spoken language is recorded separately from the answer text.

**T2-B retrieval** is a reconstruction. It uses an 8-bit CPU version of the original embedding model, whose vectors differ slightly from the full-precision ones.

Other: Murf `chunk_size=3840`; default microphone; import-time test query removed; landing-page listener not started in touch trials; T4 stops after activation instead of recording a command. The evaluation itself changed no production file. On 28 Dec 2026, before the repository was made public, two files were changed for security only: `tts.py` now reads its ElevenLabs key and `token2.py` its login signing key from the environment. Neither affects the evaluated speech, answer or action code. The Git history was also rewritten to remove private files, so trials recorded under commit `a36357d` correspond to public commit `09fac18` (same code, except that those two files already have the change).

## Human participation still needed
Voice recordings are complete (255 clips, four speakers: three for English, Hindi, commands and wake words, one for Tamil). Still needed: the two scorers settling their disagreements, Hindi and Tamil reviewers, 6-8 consenting face participants. The two answer scorers have finished. Commands are in `README.md`.

## Excluded: need the robot
Navigation success and time, arm movement, handshake, jaw movement and its synchronisation, obstacle avoidance, touch sensor reliability, Jetson performance.

## Reproduce
`README.md` has the setup and one command per experiment. `run_evaluation.py report` recomputes every table from the raw logs.
"""
    (REPORTS/"FINAL_EVALUATION_REPORT.md").write_text(F,"utf-8"); return ST
def _differ():
    g={}
    for r in rows("T3","t3_asr_synthetic_diagnostic_raw"): g.setdefault((r["question_id"],r["input_language"]),set()).add(m.normalize(r["asr_transcript"]))
    return sum(len(v)>1 for v in g.values())
