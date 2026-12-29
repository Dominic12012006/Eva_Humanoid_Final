# T2 answer quality

## Status: COMPLETE

Expected 57, attempted 57, successful 52, failed 5, pending 0.


Three of the 60 planned questions (V04, V08, V10: how many people) were dropped before any model saw the photos, because the people in those three scenes cannot be counted reliably. The five scenes are phone photos, resized to webcam size, described by a person beforehand; they are not views from EVA's camera.

### T2-B retrieval versus Search
## Status: COMPLETE

Expected 40, attempted 40, successful 34, failed 6, pending 0.


The deployed code has no retrieval, so the RAG arm would evaluate a **reconstruction** from `chunks.py` and commented-out code, not the deployed system.

| method | questions | valid answers | result too long for model | did not search | median ms | max ms |
|---|---|---|---|---|---|---|
| Handbook retrieval | 20 | 20 | 0 | 0 | 1032 | 1377 |
| Web search | 20 | 14 | 5 | 1 | 2217 | 2919 |

Both methods used `openai/gpt-oss-120b` with the same prompt and no scene step. No handbook answer used web search. Time covers finding the evidence and writing the answer, not speech. The medians are over different questions, because only valid answers are timed. The failures come from Groq's search tool and this model, and say nothing about Google Search with Gemini. Scoring sheets are blinded, and citation marks are removed from them because only searched answers had any.

Two people have scored both sets; their disagreements have not been settled. See `reports/PAPER_METRICS.md`. Answers come from alternative models (see the final report). Quota stops are listed in `results/quota_log.jsonl` and are not counted as failures.
