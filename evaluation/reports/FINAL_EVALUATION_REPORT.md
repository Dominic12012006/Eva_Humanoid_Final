# EVA HRI evaluation: final report

**The evaluation is incomplete.** With real voices, T1-A has 20 of the 20 trials in the agreed smaller study, and T3 and spoken T6 have 45 and 20 trials. T2 has 52 of 57 answers, scored by two people. Face recognition (T5) has not been tested on people. The agreed smaller study is complete except for face recognition. Trials beyond it have not been run. What has been measured is listed below with its limits. No missing value has been filled in.

T1 with real voices began on 28 December 2026 on substitute Groq models; see `results/T1/t1_report.md`. A smaller run with substitute models and synthetic speech was done on 27 December 2026. Its results are in `reports/ALTERNATIVE_SETUP_RESULTS.md` and must not be presented as the deployed system or as human speech.

## Status
| Experiment | Expected | Attempted | Successful | Failed | Status |
|---|---|---|---|---|---|
| T1-A synthetic, alternative models | 20 | 20 | 20 | 0 | COMPLETE |
| T1-B synthetic, alternative models | 20 | 5 | 5 | 0 | PARTIALLY_COMPLETE |
| T3 synthetic, alternative models | 45 | 15 | 15 | 0 | PARTIALLY_COMPLETE |
| T6 synthetic speech, alternative models | 20 | 20 | 20 | 0 | COMPLETE |
| T1-A | 100 | 20 | 18 | 2 | PARTIALLY_COMPLETE |
| T1-B | 40 | 20 | 20 | 0 | PARTIALLY_COMPLETE |
| T2 | 57 | 57 | 52 | 5 | COMPLETE |
| T2-B | 40 | 40 | 34 | 6 | COMPLETE |
| T3 | 135 | 45 | 34 | 11 | PARTIALLY_COMPLETE |
| T4-A/B human | 160 | 160 | 160 | 0 | COMPLETE |
| T4-A/B synthetic diagnostic | 160 | 160 | 160 | 0 | COMPLETE |
| T4-C | 8 | 8 | 8 | 0 | COMPLETE |
| T5 | 1080 | 0 | 0 | 0 | PENDING_HUMAN_INPUT |
| T6 speech | 50 | 20 | 20 | 0 | PARTIALLY_COMPLETE |
| T6 rule diagnostic | 50 | 50 | 50 | 0 | COMPLETE |
| T3 synthetic ASR diagnostic | 90 | 90 | 90 | 0 | COMPLETE |

Raw-data validation: passed (739 rows checked).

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
Ubuntu 22.04.5 LTS, kernel 6.8.0-149-generic, Intel(R) Core(TM) i3-10110U CPU @ 2.10GHz (4 threads), 7.6 GB RAM, no discrete GPU, Python 3.10.12, ROS 2 Humble, commit `3df6075`. Full snapshots are in `results/environment/`. These are laptop measurements and do not represent the Jetson or the robot.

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
52 of 57 answers collected, on the alternative models.

| Category | Questions | No answer | Scorer 1: correct / partly / wrong | Scorer 2: correct / partly / wrong |
|---|---|---|---|---|
| General knowledge | 20 | 0 | 20 / 0 / 0 | 20 / 0 / 0 |
| Campus and handbook | 20 | 4 | 10 / 1 / 9 | 13 / 2 / 5 |
| Follow-up (memory) | 10 | 1 | 9 / 0 / 1 | 9 / 0 / 1 |
| Camera | 7 | 0 | 4 / 3 / 0 | 7 / 0 / 0 |
| **Overall** | 57 | 5 | 43 / 4 / 10 | 49 / 2 / 6 |

Questions with no answer were scored Wrong and stay in every denominator unless stated. EVA had searched the web for 17 of the 52 questions it answered.

#### Correctness using both scorers

| Category | Both said Correct | 95% interval | At least one said Correct | Both said Correct, answered only |
|---|---|---|---|---|
| General knowledge | 20/20 (100.0%) | 83.9–100.0 | 20/20 (100.0%) | 20/20 (100.0%) |
| Campus and handbook | 10/20 (50.0%) | 29.9–70.1 | 13/20 (65.0%) | 10/16 (62.5%) |
| Follow-up (memory) | 9/10 (90.0%) | 59.6–98.2 | 9/10 (90.0%) | 9/9 (100.0%) |
| Camera | 4/7 (57.1%) | 25.0–84.2 | 7/7 (100.0%) | 4/7 (57.1%) |
| **Overall** | 43/57 (75.4%) | 62.9–84.8 | 49/57 (86.0%) | 43/52 (82.7%) |

The scorers haven't settled their disagreements, so there is no agreed final score. Report the first and third result columns as the lower and upper bounds.

#### Agreement between scorers

| Rating | Answers | Raw agreement | Cohen's kappa |
|---|---|---|---|
| Correctness, main test | 57 | 86.0% | 0.58 |
| Too long, main test | 57 | 87.7% | 0.00 |
| Correctness, handbook vs web | 40 | 77.5% | 0.60 |
| Too long, handbook vs web | 40 | 100.0% | undefined |

Kappa for "too long" isn't informative: Scorer 1 marked 7 of 57 main-test answers too long and Scorer 2 marked 0. Kappa is undefined for the second set because every rating was "No".

The scorers also judged whether the shortened spoken version changed the meaning. Scorer 1 said yes for 13 answers and Scorer 2 for 2, so this measure is not reliable.

#### Handbook retrieval versus web search

| Method | Questions | Failed | Scorer 1: correct / partly / wrong | Scorer 2: correct / partly / wrong | Both said Correct | Both said Correct, valid only | Median (s) | Max (s) |
|---|---|---|---|---|---|---|---|---|
| Handbook retrieval | 20 | 0 | 12 / 1 / 7 | 12 / 5 / 3 | 12/20 (60.0%) | 12/20 (60.0%) | 1.03 | 1.38 |
| Web search | 20 | 6 | 10 / 2 / 8 | 13 / 2 / 5 | 10/20 (50.0%) | 10/14 (71.4%) | 2.22 | 2.92 |

Paired by question, 6 were correct only with the handbook and 4 only with web search (exact McNemar p = 0.75). **This doesn't show that either method is more accurate.** Time covers finding evidence and writing the answer, on valid answers only.
### T2-B: handbook retrieval versus web search
| method | questions | valid answers | result too long for model | did not search | median ms | max ms |
|---|---|---|---|---|---|---|
| Handbook retrieval | 20 | 20 | 0 | 0 | 1032 | 1377 |
| Web search | 20 | 14 | 5 | 1 | 2217 | 2919 |

Both methods used `openai/gpt-oss-120b` with the same prompt and no scene step. No handbook answer used web search. Time covers finding the evidence and writing the answer, not speech. The medians are over different questions, because only valid answers are timed. The failures come from Groq's search tool and this model, and say nothing about Google Search with Gemini. Scoring sheets are blinded, and citation marks are removed from them because only searched answers had any.
### T3: real voices
**Real voices, substitute models.** Answers and classifier use `openai/gpt-oss-120b` with Groq browser search, scenes use `qwen/qwen3.8-27b`. These are not results of the deployed Gemini system.

Agreed smaller study: 5 questions x 9 language pairs. 45 attempted, 34 answered. 11 of the 11 failures are the substitute model rejecting an over-long web search result (`context_length_exceeded`).

The reply was detected as the chosen language in 28 of 34 answers.

| spoken | reply | attempted | answered | reply in chosen language | WER pct | CER pct | median ms |
|---|---|---|---|---|---|---|---|
| English | English | 5 | 3 | 3 | 0.0 | 0.0 | 5671 |
| English | Hindi | 5 | 4 | 4 | 0.0 | 0.0 | 7913 |
| English | Tamil | 5 | 4 | 3 | 0.0 | 0.0 | 6371 |
| Hindi | English | 5 | 5 | 3 | 35.1 | 61.6 | 7522 |
| Hindi | Hindi | 5 | 2 | 2 | 37.8 | 68.6 | 6313 |
| Hindi | Tamil | 5 | 3 | 3 | 35.1 | 57.0 | 6933 |
| Tamil | English | 5 | 4 | 3 | 11.1 | 3.4 | 7293 |
| Tamil | Hindi | 5 | 4 | 3 | 11.1 | 6.0 | 6669 |
| Tamil | Tamil | 5 | 5 | 4 | 18.5 | 6.0 | 6782 |

| spoken | attempted | answered | reply in chosen language | WER pct | CER pct | median ms |
|---|---|---|---|---|---|---|
| English | 15 | 11 | 10 | 0.0 | 0.0 | 7189 |
| Hindi | 15 | 10 | 8 | 36.0 | 62.4 | 7227 |
| Tamil | 15 | 13 | 10 | 13.6 | 5.2 | 7093 |

- Each recording is used three times, once per reply language, so trials are not independent recordings, and there are few speakers (three for English and Hindi, one for Tamil).
- The touch path tells Scribe the **reply** language, not the spoken one, so the hint is wrong whenever the two differ.
- Hindi WER and CER count English loanwords in Latin script (`Campus` for `कैंपस`) as errors.
- Reply language is judged from the script of the text. An answer mixing English names with Hindi or Tamil can be counted as English. People still need to check language and correctness.
- Tamil references were machine-written, read aloud from an English-letter version, and not checked by a Tamil reader.
### T3: Scribe on synthetic speech
| Spoken | language_code sent | n | No transcript | WER % | CER % | Exact match |
|---|---|---|---|---|---|---|
| en | eng | 30 | 0 | 0.0 | 0.0 | 30 |
| hi | eng | 15 | 0 | 21.0 | 47.4 | 5 |
| hi | hin | 15 | 0 | 21.0 | 47.4 | 5 |
| ta | eng | 15 | 0 | 9.4 | 1.1 | 10 |
| ta | tam | 15 | 0 | 9.4 | 1.1 | 10 |

Synthetic speech from one Murf voice (Anisha), 15 sentences per language, each sent twice. **Not a human-speech result.** Clean synthetic audio is easier than a person in a hall, and there is one "speaker".

- Of 45 utterances, 0 gave different words (after removing case and punctuation) when Scribe was sent `eng`, the code the hands-free path always uses, instead of the correct language code.
- Hindi errors are mainly English loanwords written in Latin script (reference `कैंपस`, output `Campus`). References are not transliterated, so WER and CER count these as errors although the words were heard correctly. Read Hindi CER with that in mind.
- Tamil errors are spacing and sandhi spelling differences (`எந்த` / `எந்தக்`).

Text rules: NFC, case-folded, punctuation removed, zero-width characters removed, words split on spaces, characters counted as base letter plus vowel signs.
### T4: wake word, human and synthetic speech

#### Human recordings
| Word | Condition | Trials | Service failures | Detected | Detection % | 95% low | 95% high | Why missed |
|---|---|---|---|---|---|---|---|---|
| assistant | noise | 30 | 0 | 29 | 96.7 | 83.3 | 99.4 | {"no_phrase_captured": 1} |
| assistant | normal | 50 | 0 | 48 | 96.0 | 86.5 | 98.9 | {"no_phrase_captured": 1, "not_understood": 1} |
| eva | noise | 30 | 0 | 17 | 56.7 | 39.2 | 72.6 | {"not_understood": 3, "transcribed_without_word": 10} |
| eva | normal | 50 | 0 | 34 | 68.0 | 54.2 | 79.2 | {"not_understood": 5, "transcribed_without_word": 11} |

By speaker, with latency from the estimated end of speech (`scripts/summarize_wake_human.py`):

| Word | Condition | Speaker | Trials | Detected | Detection % | Median ms | P90 ms | Max ms |
|---|---|---|---|---|---|---|---|---|
| assistant | noise | P1 | 10 | 10 | 100.0 | 3023.7 | 3214.4 | 3263.5 |
| assistant | noise | P2 | 10 | 10 | 100.0 | 2923.9 | 3069.0 | 3094.7 |
| assistant | noise | P3 | 10 | 9 | 90.0 | 3052.1 | 3158.8 | 3223.0 |
| assistant | noise | all | 30 | 29 | 96.7 | 2994.9 | 3156.0 | 3263.5 |
| assistant | normal | P1 | 17 | 16 | 94.1 | 3017.9 | 3116.8 | 3160.3 |
| assistant | normal | P2 | 17 | 17 | 100.0 | 2934.5 | 3236.8 | 3389.2 |
| assistant | normal | P3 | 16 | 15 | 93.8 | 3017.2 | 3114.2 | 3228.2 |
| assistant | normal | all | 50 | 48 | 96.0 | 2964.4 | 3142.6 | 3389.2 |
| eva | noise | P1 | 10 | 3 | 30.0 | 2985.7 | 3051.0 | 3067.3 |
| eva | noise | P2 | 10 | 7 | 70.0 | 1366.7 | 2909.4 | 2958.7 |
| eva | noise | P3 | 10 | 7 | 70.0 | 1505.8 | 3260.6 | 3389.4 |
| eva | noise | all | 30 | 17 | 56.7 | 1468.9 | 3110.3 | 3389.4 |
| eva | normal | P1 | 17 | 14 | 82.4 | 2171.2 | 3209.2 | 3345.8 |
| eva | normal | P2 | 17 | 10 | 58.8 | 2886.6 | 3079.9 | 3114.5 |
| eva | normal | P3 | 16 | 10 | 62.5 | 1557.7 | 3113.4 | 3167.4 |
| eva | normal | all | 50 | 34 | 68.0 | 2737.3 | 3122.1 | 3345.8 |

**Three speakers, ten sentence patterns, one take per clip.** Clips were recorded on the speakers' own laptops, sent as WAV and played into EVA's listener through a virtual microphone, so this is not a live test in the room. Speakers and sentences repeat, so the intervals are optimistic and nothing here shows speaker-independent performance. "Noise" was a TV or talking at an uncontrolled level. By measurement P3's noise clips have about the same background level as P3's quiet clips; the organiser listened and confirmed noise is present. Compare noise with quiet for P1 and P2 only.

**Do not quote these latencies as precise.** Many clips end abruptly, often with a short sound consistent with the recorder's stop key. That sound can be mistaken for the end of speech and may also restart the listener's 1 s pause. Detection is judged separately from this timing.

#### Synthetic speech
| Word | Condition | Trials | Service failures | Detected | Detection % | 95% low | 95% high | Why missed | Median ms | P90 ms | Max ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| assistant | noise | 30 | 0 | 18 | 60.0 | 42.3 | 75.4 | {"not_understood": 2, "transcribed_without_word": 10} | 2973.9 | 5801.8 | 6580.5 |
| assistant | normal | 50 | 0 | 46 | 92.0 | 81.2 | 96.8 | {"no_phrase_captured": 2, "transcribed_without_word": 1, "not_understood": 1} | 2686.9 | 2983.6 | 3313.6 |
| eva | noise | 30 | 0 | 3 | 10.0 | 3.5 | 25.6 | {"not_understood": 3, "transcribed_without_word": 24} | 1515.2 | 4461.8 | 5198.4 |
| eva | normal | 50 | 0 | 14 | 28.0 | 17.5 | 41.7 | {"no_phrase_captured": 6, "transcribed_without_word": 24, "not_understood": 6} | 1414.9 | 2785.8 | 2913.3 |

**Synthetic speech, five Murf voices, ten sentence patterns.** The trials are 80 clips per word, but noise clips reuse voices and sentences, so they are not 80 independent speakers' samples and the intervals are optimistic. Nothing in this synthetic table supports a claim about real speakers. Noise is other people reading aloud (LibriSpeech) at 10 dB SNR, before, during and after the phrase.

Latency runs from the end of the spoken phrase to the start of command listening. It includes the 1 s pause the listener waits for and the Google request. System load was high (1-minute average 18.3, on 4 threads) because of unrelated programs on the laptop, so treat latency as an upper estimate.

"no_phrase_captured" means the phrase never reached a recogniser: the energy-based listener ignored or never finished it.

#### False activations
| Word | Hours | False activations | Per hour | 95% upper bound per hour | Phrases captured | Transcribed | Service errors |
|---|---|---|---|---|---|---|---|
| assistant | 1.008 | 0 | 0.0 | 2.97 | 537 | 513 | 0 |
| eva | 1.008 | 1 | 0.99 | 4.71 | 537 | 515 | 0 |

Human read speech from a public corpus, played in real time to the live listener. It is reading, not conversation. The same audio was used for both words. A count of zero does not mean the true rate is zero; use the upper bound.
Text that triggered: {"T4C-eva-part1": ["relevance we shall get there someday"]}
### T6: real voices
**Real voices, substitute models.** Answers and classifier use `openai/gpt-oss-120b` with Groq browser search, scenes use `qwen/qwen3.8-27b`. These are not results of the deployed Gemini system.

| Measure | Result |
|---|---|
| Commands with the right action | 12 of 12 |
| Correct `arm_state` message | 6 of 6 |
| Messages on `/place` | 0 for 6 place commands |
| Confusing sentences that wrongly triggered | 5 of 8 |
| End of speech to `arm_state` | median 5014 ms, max 5679 ms (n=6) |

Wrong triggers: `Tell me about the first President of India.` → place:IR; `Which bird is the national bird?` → place:IR; `When is your birthday?` → place:IR; `Who won the third match?` → place:IR; `What is an Othello board?` → hello+place:IR.

The negative sentences were chosen to be confusing, so this is not a rate to expect in normal conversation.
### T6: action rules on typed text
| Group | Positive | Detected | Negative | False triggers | Arm message expected | Arm message correct | Place expected | /place messages |
|---|---|---|---|---|---|---|---|---|
| all | 30 | 30 | 20 | 10 | 18 | 18 | 12 | 0 |
| bye | 6 | 6 | 0 | 0 | 6 | 6 | 0 | 0 |
| handshake | 6 | 6 | 0 | 0 | 6 | 6 | 0 | 0 |
| hello | 6 | 6 | 0 | 0 | 6 | 6 | 0 | 0 |
| place:IR | 6 | 6 | 0 | 0 | 0 | 0 | 6 | 0 |
| place:admission | 6 | 6 | 0 | 0 | 0 | 0 | 6 | 0 |

The original `detect_place()` and `play_streaming_audio()` were called with typed text; messages went through real local ROS and were recorded in a bag. Speech recognition, the language models and TTS audio were not involved, so this measures the **rules only**. The negative sentences were deliberately written to contain trigger letters, so the false-trigger share is not a rate to expect in normal conversation.

False triggers: `Tell me about the first president of India` → place:IR; `Which bird is the national bird?` → place:IR; `When is your birthday?` → place:IR; `Who won the third match?` → place:IR; `What do students do in their free time?` → place:IR; `How do airplanes fly?` → place:IR; `What is an Othello board game?` → hello; `Explain virtual reality to me` → place:IR; `Who directed that movie?` → place:IR; `How does a circuit work?` → place:IR.

Causes: triggers are matched as letters inside other words (`ir` in "first", "hello" in "Othello"). In the full pipeline the same place test is also applied to EVA's own answer, which this diagnostic does not cover.

`/place` received no messages for any place command, because `publish_place()` is never called. Text to `arm_state` publication took a median of 0.4 ms (n=19); this excludes everything before the rule.

A published message is not evidence of arm movement, jaw movement or navigation.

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
