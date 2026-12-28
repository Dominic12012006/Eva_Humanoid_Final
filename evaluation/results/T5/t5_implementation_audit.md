# T5 implementation audit (code inspection; no measurements)

Line numbers refer to `Eva-main/face_recog/recog2.py`; `recog.py` has the same recognition logic at lines 117-176.

| Question | Finding | Evidence |
|---|---|---|
| Embedding | dlib ResNet 128-D encoding through `face_recognition.face_encodings`, library defaults (`num_jitters=1`, small landmark model) | recog2.py:42, 81 |
| Face detector | `face_locations(rgb_frame)` with no `model` argument: dlib HOG frontal detector, 1x upsampling | recog2.py:80 |
| Enrollment | At every start-up, all images in `dataset/<person>/` are encoded; an image is used only if exactly one face is found, otherwise it is dropped without a message | recog2.py:35-45 |
| Enrollment capture | 30 images per person, one every 5th frame, one session, one pose set; images are near-consecutive video frames | image.py:8-9, 32 |
| Metric | Euclidean distance (`face_distance` is `np.linalg.norm`) | recog2.py:94 |
| Decision | Single nearest encoding (`argmin`) over all images; accepted if `best_distance < 0.48` | recog2.py:95-100 |
| Threshold is 0.48? | Yes, in both scripts. The library's own default tolerance is 0.6, so EVA is stricter | recog.py:147, 175; recog2.py:63, 99 |
| Comparison direction correct? | Yes. Smaller distance means more similar, and `<` accepts smaller distances | recog2.py:99 |
| Unknown rejection | Name stays `"Unknown"` when the threshold is not met. No margin test between the two closest people: the 0.05 margin exists only in commented-out code | recog2.py:98; recog.py:31, 58 |

## Problems found
1. **Recognised names never reach the language model.** Recognition publishes a plain string on `face_name` (recog2.py:18), but `app.py:28-33` subscribes to `/faces` and expects JSON with a `faces` list. Nothing in the repository publishes `/faces`, so the prompt always says "No known visible people."
2. **Empty dataset crash.** With no usable encodings, `np.argmin` of an empty array raises an exception (recog2.py:95).
3. **Camera index 4 is hard-coded** (recog2.py:67). The laptop webcam is index 0; the evaluation uses 0.
4. **Relative dataset path**: the script works only when started from `face_recog/` (recog2.py:35).
5. **One message per face, no association**: with several people, names are published one after another on the same topic, and in recog2.py each face also commands the neck servo.
6. A HOG *frontal* detector is expected to miss faces turned far to the side. The 60 degree condition measures this; no result is assumed here.

## How the evaluation reproduces it
`evalkit/t5.py` restates the per-frame logic, because the originals are scripts with a camera loop. `tests/test_face_fidelity.py` fails if the production lines change. Differences: camera index 0, a separate enrollment database, and the `dlib-bin` prebuilt wheel in place of a source build. The production dataset was not opened, because consent for this study has not been recorded for the people in it.
