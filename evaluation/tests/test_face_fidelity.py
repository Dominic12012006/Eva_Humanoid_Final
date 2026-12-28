import pathlib
F = pathlib.Path(__file__).resolve().parents[2]/"Eva-main/face_recog"
NEED = ["encodings = face_recognition.face_encodings(image)","if len(encodings) == 1:","THRESHOLD = 0.48","face_locations = face_recognition.face_locations(rgb_frame)",
        "face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)","distances = face_recognition.face_distance(known_encodings, face_encoding)","best_idx = np.argmin(distances)","if best_distance < THRESHOLD:","name = known_names[best_idx]"]
def test_production_logic_unchanged():
    for f in ("recog.py","recog2.py"):
        live = [l.strip() for l in (F/f).read_text().splitlines() if not l.lstrip().startswith("#")]
        for n in NEED: assert n in live, (f,n)
if __name__=="__main__": test_production_logic_unchanged(); print("ok face fidelity")
