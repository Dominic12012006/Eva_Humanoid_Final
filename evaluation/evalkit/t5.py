"""T5 face recognition. recog2.py is a script with a camera loop, so its per-frame logic is restated here line for line;
tests/test_face_fidelity.py fails if the production lines change. No image leaves the laptop."""
import json, os, time
from .common import meta, snapshot
from .paths import PRIVATE
from .store import Store
THRESHOLD = 0.48                                              # recog2.py:63
LIGHT, ANGLE, DIST = ("bright","normal","dim"), (0,30,60), (1,2)
ENROLL = PRIVATE/"faces"/"enroll"; EVAL = PRIVATE/"faces"/"eval"
def train(path=ENROLL):
    """recog2.py:32-45"""
    import face_recognition
    enc, names = [], []
    for person in sorted(os.listdir(path)):
        for img in sorted(os.listdir(path/person)):
            e = face_recognition.face_encodings(face_recognition.load_image_file(str(path/person/img)))
            if len(e)==1: enc.append(e[0]); names.append(person)
    return enc, names
def recognise(frame_bgr, enc, names):
    """recog2.py:78-100. One result per detected face."""
    import cv2, face_recognition, numpy as np
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB); loc = face_recognition.face_locations(rgb); out=[]
    for e,l in zip(face_recognition.face_encodings(rgb,loc), loc):
        d = face_recognition.face_distance(enc,e); i = np.argmin(d); name = "Unknown"
        if d[i] < THRESHOLD: name = names[i]
        out.append({"name": name, "distance": float(d[i]), "box": l})
    return out
def _cam():
    import cv2; c = cv2.VideoCapture(0)
    if not c.isOpened(): raise SystemExit("webcam not available")
    return c
def enroll(pid):
    """image.py: 30 images, every 5th frame, exactly one face. Separate database; production dataset is never touched."""
    import cv2, face_recognition
    if input(f"Has {pid} given consent to local storage of face images for this study? (yes/no) ").strip().lower()!="yes": return
    d = ENROLL/pid; d.mkdir(parents=True, exist_ok=True); n=len(os.listdir(d)); k=0; cap=_cam()
    while n<30:
        ok,f = cap.read(); k+=ok
        if not ok: continue
        locs = face_recognition.face_locations(cv2.cvtColor(f,cv2.COLOR_BGR2RGB), model="hog"); view=f.copy()
        if len(locs)==1 and k%5==0: cv2.imwrite(str(d/f"{n:03}.jpg"),f); n+=1
        cv2.putText(view,f"{pid} {n}/30  q=quit",(20,40),0,1,(0,255,0),2); cv2.imshow("Enrollment",view)
        if cv2.waitKey(1)&0xFF==ord("q"): break
    cap.release(); cv2.destroyAllWindows(); print(f"{pid}: {n} of 30 enrolment photos saved")
def capture(pid, enrolled):
    """Guided: 18 conditions x 10 frames, 0.7 s apart so frames are not near-duplicates."""
    import cv2
    has = (ENROLL/pid).is_dir() and len(os.listdir(ENROLL/pid))>0      # the expected answer depends on this, so a forgotten option must not pass
    if enrolled and not has: raise SystemExit(f"{pid} is not enrolled. Run face-enroll --id {pid} first, or add --not-enrolled if this person should stay unknown.")
    if not enrolled and has: raise SystemExit(f"{pid} is already enrolled, so --not-enrolled is wrong here.")
    if input(f"Consent confirmed for {pid}? (yes/no) ").strip().lower()!="yes": return
    sess = time.strftime("%Y%m%dT%H%M%S"); cap=_cam()
    for li in LIGHT:
        for di in DIST:
            for an in ANGLE:
                d = EVAL/pid/f"{li}_{an}_{di}"; d.mkdir(parents=True, exist_ok=True)
                n = len(list(d.glob("*.jpg")))                  # resume a half-finished condition instead of adding ten more
                if n>=10: continue
                go=False; last=0
                while n<10:
                    ok,f = cap.read()
                    if not ok: continue
                    v=f.copy(); cv2.putText(v,f"{pid}: {li} light, face turned {an} deg, {di} m",(15,35),0,.8,(0,255,255),2); cv2.putText(v,f"{n}/10" if go else "SPACE = start   q = quit",(15,70),0,.8,(0,255,0),2); cv2.imshow("T5 capture",v); k=cv2.waitKey(1)&0xFF
                    if k==ord("q"): cap.release(); cv2.destroyAllWindows(); return
                    if k==32: go=True
                    if go and time.monotonic()-last>.7: cv2.imwrite(str(d/f"{sess}_{n:02}.jpg"),f); n+=1; last=time.monotonic()
                (d/"meta.json").write_text(json.dumps({"pid":pid,"enrolled":enrolled,"session":sess}))
    cap.release(); cv2.destroyAllWindows(); print(f"{pid}: all 18 conditions captured")
def check():
    """Who has been captured so far."""
    for t,b in (("enrolled photos",ENROLL),("test photos",EVAL)):
        for p in sorted(b.iterdir()) if b.exists() else []: print(f"{p.name}: {len(list(p.rglob('*.jpg')))} {t}")
def evaluate():
    import cv2
    store=Store("T5","t5_face_recognition_raw"); done=store.done()
    if not ENROLL.exists() or not EVAL.exists(): raise SystemExit("PENDING_HUMAN_INPUT: run face-enroll and face-capture first")
    enc,names=train(); snapshot("T5",{"encodings":len(enc),"people":len(set(names))})
    for mt in sorted(EVAL.rglob("meta.json")):
        i=json.loads(mt.read_text()); li,an,di=mt.parent.name.split("_")
        for f in sorted(mt.parent.glob("*.jpg")):
            tid=f"T5-{i['pid']}-{mt.parent.name}-{f.stem}"
            if tid in done: continue
            im=cv2.imread(str(f)); t=time.monotonic(); r=recognise(im,enc,names); ms=round((time.monotonic()-t)*1000,1)
            b=max(r,key=lambda x:(x["box"][2]-x["box"][0])) if r else None; p=b and b["name"]; E=i["enrolled"]
            store.add({**meta("T5",tid),"session_id":i["session"],"participant":i["pid"],"enrolled":E,"lighting":li,"angle_deg":int(an),"distance_m":int(di),"frame_id":f.stem,"expected_identity":i["pid"] if E else "Unknown","predicted_identity":p,
                "faces_detected":len(r),"face_detected":bool(r),"score_euclidean":b and round(b["distance"],4),"threshold":THRESHOLD,"correct_identification":E and p==i["pid"],"wrong_identification":bool(E and p and p not in("Unknown",i["pid"])),
                "false_rejection":bool(E and p=="Unknown"),"unknown_rejection":bool(not E and p=="Unknown"),"false_acceptance":bool(not E and p and p!="Unknown"),"processing_ms":ms,"status":"success"})
