# Verified architecture and differences from the stated configuration

Paths are relative to `Eva-main/backend/`. "Stated" is the configuration given in the evaluation brief.

## What actually runs
**Hands-free** (`dashboard_listen_fin.py`): background listener (energy-based phrase detection, `pause_threshold = 1`) → **Google Web Speech** transcribes each phrase → substring test for `assistant` → `listen(timeout=5, phrase_time_limit=10)` → Scribe v1 with `language_code='eng'` → Groq Llama classifier → scene description → Gemini 2.5 Flash with Search → place keywords → **Groq Llama summary** → arm keyword → Murf.
**Touch** (`main.py`, `POST /upload_audio`): browser recording → Scribe v1 with the selected language → classifier → scene → Gemini → Murf. No conversation memory, no summary, no place detection and no ROS messages (`play_streaming_audio(answers)` is called without a node, line 522).

## Stated versus implemented
| Item | Stated | Implemented | Evidence |
|---|---|---|---|
| Command ASR | Scribe v1 | Confirmed | voice.py:37, 53 |
| Wake word ASR | (not mentioned) | Google Web Speech, default en-US | dashboard_listen_fin.py:176 |
| Answer model | Gemini 2.5 Flash + Search | Confirmed | app.py:152-164 |
| Scene model | (not mentioned) | `gemini-3-flash-preview`, called for **every** query before the answer | app.py:140-149 |
| Classifier | decides RAG | Groq `llama-3.3-70b-versatile`; asks whether an **image** is needed. Both outcomes call the same function, so it adds delay but cannot change the answer | app.py:173-184, 211-219 |
| RAG | existing pipeline | **Not present.** Retrieval is commented out and `rag_query()` only calls `call_llm_norm()`. The committed Chroma database holds 0 collections and 0 embeddings | app.py:191-219 |
| Summary step | (not mentioned) | Extra Groq call between Gemini and Murf (hands-free only). The spoken text is not the Gemini answer | dashboard_listen_fin.py:262 |
| TTS | Murf | Confirmed: FALCON, voice Anisha, for all three languages; no locale is sent | ttsmurf.py:116-122 |
| Wake word | `assistant` | Confirmed, but hard-coded as a substring; the `wake_words` list is never read | dashboard_listen_fin.py:162, 186 |
| Languages | English, Hindi, Tamil | Hands-free always tells Scribe `eng`; the dashboard language only changes the reply | dashboard_listen_fin.py:211 |
| `/place` | published | **Never published.** `publish_place()` has no caller; the place is only written to `pending_place.txt` | dashboard_listen_fin.py:34, 257 |
| Face names in answers | - | Never arrive: recognition publishes `face_name`, the backend listens to `/faces` | recog2.py:18, app.py:28-33 |
| Jaw command | - | None in this repository. `talk_state` is the only related signal | - |

## Behaviour found while running it
1. **No sound with current Murf streaming.** `ttsmurf.py:147` discards every chunk that is not exactly 3840 bytes. On this laptop Murf sent chunks of 16378, 2822, ... bytes and 0 % of the audio passed. The evaluation passes the SDK option `chunk_size=3840`; without it t5 and t6 do not exist.
2. **`talking` is published before any audio exists** (ttsmurf.py:65-69, when the device opens) and again at the first valid chunk. The first message is not playback start. The evaluation times the first `stream.write()` separately.
3. **EVA listens to herself.** `play_streaming_audio()` returns immediately, so the wake listener restarts before playback starts.
4. **The battery node never starts** when `main.py` is imported: `Context.init() must only be called once`, because app.py has already initialised ROS.
5. **Short phrases are dropped.** SpeechRecognition raises its energy threshold during speech, so a short loud phrase can fall under the 0.3 s minimum and is discarded before any recogniser hears it.
6. **EVA cannot answer any question today.** Both paths call `llama-3.3-70b-versatile` first, and Groq shut that model down on 16 August 2026 (404 on 27 December 2026). The error is caught and only printed, so hands-free users hear nothing.

## How the evaluation reproduces the deployment
The evaluation itself changed no production file. On 28 Dec 2026, before the repository was made public, two files were changed for security only: `tts.py` now reads its ElevenLabs key and `token2.py` its login signing key from the environment. Neither affects the evaluated speech, answer or action code. The Git history was also rewritten to remove private files, so trials recorded under commit `a36357d` correspond to public commit `09fac18` (same code, except that those two files already have the change). `evalkit/loader.py` applies a closed list of in-memory substitutions: robot paths to a sandbox, microphone index 25 to the default, the import-time test query removed, blocking start-up loop started by the harness, and for T4-B the wake word. Each must match an exact number of times or the run aborts. The list and the SHA-256 of each source file are saved in `results/environment/`. Environment names are mapped (`ELEVENLABS_API_KEY` → `elevenapi`, `GEMINI_API_KEY` → `googleapi`). Three changes affect behaviour: the Murf `chunk_size` option, `openai/gpt-oss-120b` in place of the retired Groq model, and `gemini-2.5-flash-lite` in place of `gemini-2.5-flash`.

The robot's package versions are not recorded in the repository. A traceback in `uvicorn.log` matches SpeechRecognition 3.12.0-3.14.3, so 3.13.0 is pinned. Other packages are current versions and may differ from the robot's.
