# T2 answer quality

## Status: PARTIALLY_COMPLETE

Expected 60, attempted 50, successful 45, failed 5, pending 10.

Waiting for:
- Gemini free tier: 20 Search-grounded answers per day on gemini-2.5-flash-lite (quota GenerateRequestsPerDayPerProjectPerModel-FreeTier); none on gemini-2.5-flash
- Webcam scenes not captured
- Two human scorers
- Groq free tier: 100 requests per day

### T2-B retrieval versus Search
## Status: BLOCKED

Expected 40, attempted 0, successful 0, failed 0, pending 40.

Waiting for:
- Gemini free tier: 20 Search-grounded answers per day on gemini-2.5-flash-lite (quota GenerateRequestsPerDayPerProjectPerModel-FreeTier); none on gemini-2.5-flash
- RAG is not in the deployed code; this arm is a reconstruction from chunks.py and commented code
- Two human scorers

The deployed code has no retrieval, so the RAG arm would evaluate a **reconstruction** from `chunks.py` and commented-out code, not the deployed system.

No scores exist until two people complete the sheets. Answers come from alternative models (see the final report). Quota stops are listed in `results/quota_log.jsonl` and are not counted as failures.
