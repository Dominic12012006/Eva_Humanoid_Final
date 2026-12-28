# T1 latency

**Real voices, substitute models.** Speech is from four people's recordings (`speaker` column). Answers, classifier and summarizer use `openai/gpt-oss-120b` (answers with Groq browser search) and scenes use `qwen/qwen3.8-27b`, so `gemini_ms` below times the Groq answer model. These are not the latencies of EVA with Gemini. The scene is a fixed campus photo. Latency covers successful trials only. The failures were `context_length_exceeded`: the search returned more text than the answer model accepts.

The user agreed a smaller study (`datasets/reduced_plan.json`): 20 T1-A trials, 10 T1-B pairs, 45 T3 trials and 20 T6 utterances. "Expected" shows the original full design.

### T1-A
## Status: PARTIALLY_COMPLETE

Expected 100, attempted 20, successful 18, failed 2, pending 80.

Waiting for:
- Gemini free tier: 20 Search-grounded answers per day on gemini-2.5-flash-lite (quota GenerateRequestsPerDayPerProjectPerModel-FreeTier); none on gemini-2.5-flash
- Webcam scenes not captured
- Groq free tier: 100 requests per day

| Stage | n | Median ms | P90 ms | Max ms |
|---|---|---|---|---|
| asr_ms | 18 | 1598.7 | 1918.8 | 2117.8 |
| classifier_ms | 18 | 432.7 | 596.9 | 742.1 |
| scene_ms | 18 | 1616.1 | 2625.2 | 2926.5 |
| gemini_ms | 18 | 1812.7 | 4262.5 | 6721.0 |
| summarize_ms | 12 | 576.2 | 811.3 | 919.1 |
| tts_first_chunk_ms | 18 | 319.1 | 453.3 | 499.5 |
| tts_to_playback_ms | 18 | 319.5 | 453.8 | 499.6 |
| playback_ms | 18 | 5332.8 | 11727.4 | 17255.4 |
| e2e_t0_t5_ms | 18 | 6417.0 | 9303.7 | 12426.3 |
| total_t0_t6_ms | 18 | 13423.4 | 18969.8 | 24575.5 |

### T1-B scene ablation
## Status: PARTIALLY_COMPLETE

Expected 40, attempted 14, successful 14, failed 0, pending 26.

Waiting for:
- Gemini free tier: 20 Search-grounded answers per day on gemini-2.5-flash-lite (quota GenerateRequestsPerDayPerProjectPerModel-FreeTier); none on gemini-2.5-flash
- Webcam scenes not captured
- Groq free tier: 100 requests per day

{
 "pairs": 7,
 "paired_diff_on_minus_off": {
  "n": 7,
  "median_ms": 1658.1,
  "p90_ms": 4077.2,
  "max_ms": 6082.2
 }
}

The runners were exercised end to end with stubbed language models (`scripts/dryrun_experiments.py`). Those runs are not results and are not stored here.
