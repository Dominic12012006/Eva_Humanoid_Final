# T6 speech to action

### Spoken experiment
## Status: PARTIALLY_COMPLETE

Expected 50, attempted 20, successful 20, failed 0, pending 30.

Waiting for:
- The agreed smaller study is complete (20 trials). The full design on EVA's own Gemini models needs Gemini billing, and more days within Groq's free limits

#### Real voices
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

### Rule-level text diagnostic (measured)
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
