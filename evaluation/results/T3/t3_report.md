# T3 multilingual

## Status: BLOCKED

Expected 135, attempted 0, successful 0, failed 0, pending 135.

Waiting for:
- Gemini free tier: 20 Search-grounded answers per day on gemini-2.5-flash-lite (quota GenerateRequestsPerDayPerProjectPerModel-FreeTier); none on gemini-2.5-flash
- Webcam scenes not captured
- Hindi and Tamil reviewers
- Groq free tier: 100 requests per day

## Supplementary diagnostic: Scribe on synthetic speech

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
