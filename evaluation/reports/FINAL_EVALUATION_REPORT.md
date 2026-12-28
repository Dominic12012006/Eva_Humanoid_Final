# EVA HRI evaluation: final report

**The evaluation is incomplete.** With real voices, T1-A has 20 of the 20 trials in the agreed smaller study, and T3 and spoken T6 have 0 and 0 trials. T2 has 45 of 60 answers, not yet scored by people. Face recognition (T5) has not been tested on people. The rest waits for free-tier API limits, webcam scenes and volunteers. What has been measured is listed below with its limits. No missing value has been filled in.

T1 with real voices began on 28 December 2026 on substitute Groq models; see `results/T1/t1_report.md`. A smaller run with substitute models and synthetic speech was done on 27 December 2026. Its results are in `reports/ALTERNATIVE_SETUP_RESULTS.md` and must not be presented as the deployed system or as human speech.

## Status
| Experiment | Expected | Attempted | Successful | Failed | Status |
|---|---|---|---|---|---|
| T1-A synthetic, alternative models | 20 | 20 | 20 | 0 | COMPLETE |
| T1-B synthetic, alternative models | 20 | 5 | 5 | 0 | PARTIALLY_COMPLETE |
| T3 synthetic, alternative models | 45 | 15 | 15 | 0 | PARTIALLY_COMPLETE |
| T6 synthetic speech, alternative models | 20 | 20 | 20 | 0 | COMPLETE |
| T1-A | 100 | 20 | 18 | 2 | PARTIALLY_COMPLETE |
| T1-B | 40 | 14 | 14 | 0 | PARTIALLY_COMPLETE |
| T2 | 60 | 50 | 45 | 5 | PARTIALLY_COMPLETE |
| T2-B | 40 | 0 | 0 | 0 | BLOCKED |
| T3 | 135 | 0 | 0 | 0 | BLOCKED |
| T4-A/B human | 160 | 160 | 160 | 0 | COMPLETE |
| T4-A/B synthetic diagnostic | 160 | 160 | 160 | 0 | COMPLETE |
| T4-C | 8 | 8 | 8 | 0 | COMPLETE |
| T5 | 1080 | 0 | 0 | 0 | PENDING_HUMAN_INPUT |
| T6 speech | 50 | 0 | 0 | 0 | BLOCKED |
| T6 rule diagnostic | 50 | 50 | 50 | 0 | COMPLETE |
| T3 synthetic ASR diagnostic | 90 | 90 | 90 | 0 | COMPLETE |

Raw-data validation: passed (621 rows checked).

## Objective
Measure EVA's existing human-robot interaction software on a laptop, without the robot, using the original code.

## Architecture and configuration
See `ARCHITECTURE_AND_DISCREPANCIES.md`. The findings that affect the paper most:
1. **There is no RAG in the deployed code.** Do not describe the system as using RAG.
2. The classifier decides whether an image is needed and cannot change the answer.
3. Every query waits for a separate scene call to `gemini-3-flash-preview`. The one smoke-test call took 11 s, which is a single observation and not a latency result.
4. A second Groq call shortens the answer before speech, so users hear a summary, not the Gemini answer.
5. Wake word recognition is Google Web Speech plus a substring test.
6. `/place` is never published, and recognised names never reach the language model.
7. Unmodified, the TTS code plays silence with Murf's current chunk sizes.

## Environment
Ubuntu 22.04.5 LTS, kernel 6.8.0-149-generic, Intel(R) Core(TM) i3-10110U CPU @ 2.10GHz (4 threads), 7.6 GB RAM, no discrete GPU, Python 3.10.12, ROS 2 Humble, commit `a36357d`. Full snapshots are in `results/environment/`. These are laptop measurements and do not represent the Jetson or the robot.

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
45 of 60 answers collected, on the alternative models. No correctness figures are given until two people have scored them.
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
**Alternative language models.** `gemini-2.5-flash-lite` answers instead of `gemini-2.5-flash`, because Search on the latter needs billing. Groq retired `llama-3.3-70b-versatile` on 16 August 2026, so `openai/gpt-oss-120b` replaces it as classifier and summarizer in every experiment that uses them (configuration `eva-alt-gptoss120b-flashlite-v1`). Those results describe EVA with these replacements, not the original deployment. The T3, T4 and T6 diagnostic rows call none of these models. In a single check, the replacement summarized a Hindi answer in English; the production prompt does not ask it to keep the language, so spoken language is recorded separately from Gemini's text.

**T2-B retrieval** is a reconstruction. It uses an 8-bit CPU version of the original embedding model, whose vectors differ slightly from the full-precision ones.

Other: Murf `chunk_size=3840`; default microphone; import-time test query removed; landing-page listener not started in touch trials; T4 stops after activation instead of recording a command. The evaluation itself changed no production file. On 28 Dec 2026, before the repository was made public, two files were changed for security only: `tts.py` now reads its ElevenLabs key and `token2.py` its login signing key from the environment. Neither affects the evaluated speech, answer or action code. The Git history was also rewritten to remove private files, so trials recorded under commit `a36357d` correspond to public commit `09fac18` (same code, except that those two files already have the change).

## Human participation still needed
Voice recordings are complete (255 clips, four speakers: three for English, Hindi, commands and wake words, one for Tamil). Still needed: five webcam scenes, two answer scorers, Hindi and Tamil reviewers, 6-8 consenting face participants. Commands are in `README.md`.

## Excluded: need the robot
Navigation success and time, arm movement, handshake, jaw movement and its synchronisation, obstacle avoidance, touch sensor reliability, Jetson performance.

## Reproduce
`README.md` has the setup and one command per experiment. `run_evaluation.py report` recomputes every table from the raw logs.
