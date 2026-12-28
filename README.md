# EVA Humanoid

Software for EVA (Enhanced Visitor Assistant), a humanoid robot built at SRM Institute of Science and Technology. EVA listens for a wake word, answers spoken questions in English, Hindi or Tamil, recognises faces and sends commands to the robot over ROS 2.

This repository holds the voice assistant, the touchscreen dashboard, face recognition, and a software-only evaluation of the system. It does not include the arm, jaw or navigation controllers.

## How it works

**Hands-free** (`Eva-main/backend/dashboard_listen_fin.py`)

1. Google Web Speech listens for the wake word, "assistant".
2. ElevenLabs Scribe v1 transcribes the question.
3. A Groq model classifies the question, and Gemini describes the camera image.
4. Gemini 2.5 Flash answers, with Google Search.
5. A Groq model shortens the answer, and Murf speaks it.

**Touch** (`Eva-main/backend/main.py`): the dashboard records a question and posts it to `/upload_audio`. This path has no wake word, conversation memory, shortening step or ROS arm commands.

### ROS 2 topics
| Topic | Type | Published by |
|---|---|---|
| `arm_state` | `std_msgs/String` | voice assistant (gestures) |
| `talk_state` | `std_msgs/String` | voice assistant (speaking or not) |
| `face_name` | `std_msgs/String` | face recognition |
| `face_offset` | `geometry_msgs/Point` | `recog.py` |
| `neck_angle` | `std_msgs/UInt16` | `recog2.py` |

## Repository layout
| Path | Contents |
|---|---|
| `Eva-main/backend/` | FastAPI server, voice pipeline, speech output, ROS nodes |
| `Eva-main/frontend/` | Next.js touchscreen dashboard |
| `Eva-main/face_recog/` | Face photo capture and recognition |
| `evaluation/` | Evaluation code, datasets, results and reports |
| `hand-book-2024-25.pdf` | SRM handbook, used by the older retrieval scripts |
| `*.py` in the root | Earlier prototypes, not used by the current system |

## Setup

You need Ubuntu 22.04, Python 3.10, ROS 2 Humble, a microphone, speakers and a webcam.

```bash
git clone https://github.com/Dominic12012006/Eva_Humanoid_Final.git
cd Eva_Humanoid_Final
sudo apt install portaudio19-dev ffmpeg
python3 -m venv .venv
source .venv/bin/activate
pip install uv
uv pip install -r evaluation/requirements.txt --no-deps
cp .env.example .env      # then fill in your keys
```

The robot's own package versions were not recorded. `evaluation/requirements.txt` lists the versions used for the laptop evaluation.

### Keys in `.env`
| Name | Used for |
|---|---|
| `elevenapi`, `ELEVENLABS_API_KEY` | ElevenLabs (the code reads both names; use the same key) |
| `groq_api` | Classifier and answer shortening |
| `googleapi` | Gemini answers and scene description |
| `MURF_API_KEY` | Speech output |
| `hf_token` | Hugging Face client |
| `JWT_SECRET_KEY` | Signing logins. Create one with `openssl rand -hex 32` |

### Change these for your machine
- **Paths:** the backend uses absolute paths from the robot (`/home/eva/...`) for the database, state files and camera frame.
- **Devices:** the camera index is `4` in `Eva-main/face_recog/`. The API server opens microphone index `25`; the voice assistant uses the default microphone.

## Running

Run each part in its own terminal, from the repository root, after:

```bash
source /opt/ros/humble/setup.bash
source .venv/bin/activate
```

```bash
# Voice assistant
python -m Eva-main.backend.dashboard_listen_fin

# API server on http://127.0.0.1:8000
uvicorn Eva-main.backend.main:app --reload

# Dashboard on http://localhost:3000
cd Eva-main/frontend && npm run dev

# Face recognition
cd Eva-main/face_recog && python recog2.py      # or recog.py
```

To enrol a face, set `PERSON_NAME` in `Eva-main/face_recog/image.py` and run it from that folder. Photos are saved to `dataset/`, which Git ignores. Only enrol people who have agreed to it.

## Known issues
- **The Groq model has been retired.** The backend calls `llama-3.3-70b-versatile`, which Groq has shut down, so EVA cannot answer until it is replaced. The evaluation used `openai/gpt-oss-120b`.
- **Speech may be silent.** `ttsmurf.py` drops audio chunks that are not exactly 3840 bytes. Passing `chunk_size=3840` to the Murf call fixed this in the evaluation.
- **The dashboard cannot be built from this repository yet,** because `package.json` is missing.
- **Handbook retrieval is switched off.** Answers come from Gemini with Google Search.
- **`/place` is never published,** so spoken place names do not start navigation.
- **The API is for local use only.** It accepts requests from any website, and some endpoints that delete data need no login. Do not expose it to a network.

## Evaluation

`evaluation/` tests the software on a laptop, without the robot. **It is still in progress**, and some tests use substitute models because of free-tier limits.

- [Final report](evaluation/reports/FINAL_EVALUATION_REPORT.md): status, method, results so far and limits
- [Architecture and differences](evaluation/reports/ARCHITECTURE_AND_DISCREPANCIES.md): what the code actually does
- [How to run it](evaluation/README.md)

Voice recordings, face photos and scene photos are not published.
