# T3 multilingual

## Status: PARTIALLY_COMPLETE

Expected 135, attempted 45, successful 34, failed 11, pending 90.

Waiting for:
- The agreed smaller study is complete (45 trials). The full design on EVA's own Gemini models needs Gemini billing, and more days within Groq's free limits
- Hindi and Tamil reviewers

## Real voices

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
