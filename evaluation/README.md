# EVA HRI evaluation

Software-level evaluation of the existing EVA code on a laptop. The evaluation does not modify production code (two security-only edits are listed in the report), and ROS runs on a private, localhost-only domain (77), so nothing can reach the robot.

## Setup
    cd evaluation
    python3 -m venv .venv && .venv/bin/pip install uv
    .venv/bin/uv pip install --python .venv/bin/python -r requirements.txt --no-deps
    source /opt/ros/humble/setup.bash
    alias ev='.venv/bin/python run_evaluation.py'
    ev check                    # which keys are present (never prints values)

`.env` in the repository root needs `ELEVENLABS_API_KEY`, `GEMINI_API_KEY` (billing enabled, for Search grounding), `MURF_API_KEY`, and `groq_api`. T2-B embeds locally (337 MB model, about 600 MB of RAM); no GPU or Hugging Face credit is needed.

## Before any run
1. Lower the microphone gain: `alsamixer -c 0`, F4, Internal Mic Boost to 0. It is at +30 dB and saturates.
2. Stop other heavy work. System load is stored with every trial.

## Commands
| Step | Command | Needs |
|---|---|---|
| Everything automatic | `scripts/run_automated.sh` | - |
| Record speech (255 short clips; resumable) | `ev record --speaker P1` (`--group questions`, `actions`, `wake-normal`, `wake-noise`) | a person |
| Capture 5 scenes with ground truth | `ev scenes` | a person |
| T1 | `ev t1-handsfree`, `ev t1-touch`, `ev t1-ablation` | keys, recordings, scenes |
| T2 | `ev t2`, `ev t2-sheets`, (two people score), `ev t2-import` | keys, scenes, 2 scorers |
| T2-B | `ev rag-index` (once), `ev t2b`, `ev t2-sheets` | billing |
| T3 | `ev t3` | keys, recordings |
| T4 human speech | `ev t4 --word assistant`, `ev t4 --word eva` | recordings |
| T5 | `ev face-enroll --id P1`; `ev face-capture --id P1` (add `--not-enrolled` for strangers); `ev t5` | 6-8 consenting people |
| T6 | `ev t6` | keys, recordings |
| Summaries, status, bundle | `ev report`, `ev validate`, `ev bundle` | - |

Every command resumes where it stopped: finished trial IDs are skipped and duplicates are refused. To repeat a failed trial, move its row out of the JSONL file and say so in the report.

## Data
`results/T*/*.jsonl` is the source of truth, one row per trial. CSV files and summaries are regenerated from it. `events.jsonl` holds every event of every trial.
`t0`-`t6` are monotonic milliseconds and comparable only within a run; `*_utc` are wall-clock times; `*_ms` are durations; missing is null, never 0.

| Time | Event |
|---|---|
| t0 | hands-free: `listen()` returns, which includes the 1 s pause that ends the phrase; touch: the recording is submitted |
| t1 / t2 | Scribe returned / classifier returned (no retrieval exists) |
| t3 / t4 | scene description returned / Gemini answer returned |
| t5 | first audio block written to the sound device (software time; `playback_output_latency_ms` is the device's own estimate of further delay) |
| t6 | sound device drained |

Stages run one after another up to TTS. Murf download and playback overlap. The Groq summary lies between t4 and t5 (`summarize_ms`).

Private data (recordings, faces, scenes, corpus) stays in `recordings/` and `private/`, excluded from Git and from the ZIP.

## Remote recordings

`EVA_Recording_Kit.zip` is built by `scripts/build_recording_kit.py` (all 255 clips over three people) or `scripts/build_recording_kit.py tamil` (the 15 Tamil clips only). Add `latin` to show the Tamil in English letters (the current ZIP), or `english` for English prompts; freely spoken clips from `english` need the spoken words written in `recordings/human/spoken_reference.json` before T1 or T3. `scripts/build_recording_kit.py noise P3` builds a kit with one person's noise clips, if they ever need redoing. Import what they return:

```
.venv/bin/python run_evaluation.py import-recordings ~/Downloads/EVA_recordings_P1.zip
.venv/bin/python run_evaluation.py import-recordings FOLDER --speaker P2 --device "phone model"   # phone files named by clip code
```

## T2 files not published here
`t2_answers_public.csv/.jsonl` replaces the current `t2_answers_raw` files: text describing private photos is withheld for the 7 camera questions. The published `t2_answers_raw` files and T2 `events.jsonl` are an older partial version. `t2_rag_vs_search_raw` will be added once the two scorers have settled their disagreements, because it shows which method wrote each answer.
