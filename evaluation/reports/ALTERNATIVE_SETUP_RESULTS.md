# Results with alternative models and synthetic speech

**These are not measurements of EVA as deployed and not human-speech results.** Answer, classifier, summarizer and scene models are all substitutes; wake word, Scribe, Murf, prompts and code path are EVA's. The scene step saw one fixed photo. The laptop was under heavy load from other programs. Groq SDK retries were off. A trial stopped by a provider limit was repeated and is listed in `results/quota_log.jsonl`; Qwen refused scene requests it expected to exceed 1000 output tokens, so long scene descriptions are under-represented.

## T1 latency (answers: Nemotron 3.5 Super VL with OpenRouter web search; scene: Qwen 3.8 27B)

| Group | n | End of question to speech, median | P90 | Max |
|---|---|---|---|---|
| all | 20 | 13.3 s | 19.4 s | 31.9 s |
| handsfree | 12 | 15.3 s | 23.3 s | 31.9 s |
| touch | 8 | 11.8 s | 14.5 s | 17.7 s |
| en | 7 | 12.0 s | 15.7 s | 18.9 s |
| hi | 7 | 14.2 s | 20.5 s | 23.8 s |
| ta | 6 | 14.8 s | 24.8 s | 31.9 s |
| campus | 7 | 16.3 s | 20.2 s | 23.8 s |
| general | 7 | 11.7 s | 16.1 s | 18.9 s |
| handbook | 6 | 13.4 s | 25.1 s | 31.9 s |

| Stage (all trials) | n | Median ms | P90 | Max |
|---|---|---|---|---|
| e2e_t0_t5_ms | 20 | 13275 | 19389 | 31895 |
| asr_ms | 20 | 1245 | 1489 | 1715 |
| classifier_ms | 20 | 484 | 662 | 709 |
| scene_ms | 20 | 1697 | 2119 | 2287 |
| gemini_ms | 20 | 8685 | 14875 | 27149 |
| summarize_ms | 12 | 622 | 774 | 913 |
| tts_first_chunk_ms | 20 | 352 | 547 | 810 |
| total_t0_t6_ms | 20 | 18265 | 25013 | 40991 |

## T1-B scene on/off, paired

`t1_scene_ablation_synthetic_raw`: 2 complete pairs of 10; differences 5174, 4233 ms. Too few for a conclusion.

## T3 languages

15 of 45 trials. Reply language needs human review: the automatic detector counts letters, so Hindi text with English names can be labelled English.

## T6 actions from synthetic speech

Expected action detected in 12 of 12 commands (11 with no extra action). False triggers in 5 of 8 deliberately confusing negatives. `/place` messages: 0.
End of speech to `arm_state`: median 4983 ms, maximum 6033 ms (n=7).

## T2 answers

50 of 60 attempted with gpt-oss-120b and Groq browser search: 45 answered, 5 failed (M10, C04, C07, C09, C20). The failures are `context_length_exceeded`: Groq's search returned more text than the model accepts. They belong to the substitute setup, not to EVA's Gemini setup, and stay in the denominator. Also 9 from the abandoned Flash-Lite run, kept separately. Not scored by people yet.

## T2-B retrieval check

Evidence passage in the top 3 for 11 of 20 questions (in the index for 20). Uses int8 bge-large.
