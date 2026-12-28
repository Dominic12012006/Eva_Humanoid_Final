# T4 wake word

### Human speech
## Status: COMPLETE

Expected 160, attempted 160, successful 160, failed 0, pending 0.


### Measured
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

### False activations
| Word | Hours | False activations | Per hour | 95% upper bound per hour | Phrases captured | Transcribed | Service errors |
|---|---|---|---|---|---|---|---|
| assistant | 1.008 | 0 | 0.0 | 2.97 | 537 | 513 | 0 |
| eva | 1.008 | 1 | 0.99 | 4.71 | 537 | 515 | 0 |

Human read speech from a public corpus, played in real time to the live listener. It is reading, not conversation. The same audio was used for both words. A count of zero does not mean the true rate is zero; use the upper bound.
Text that triggered: {"T4C-eva-part1": ["relevance we shall get there someday"]}
