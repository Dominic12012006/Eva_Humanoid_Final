import cv2
import face_recognition
import os

# ---------------- CONFIG ----------------
PERSON_NAME = "deep sir"        # Change name if needed
CAMERA_INDEX = 4         # Use working camera (2 / 4 etc.)
MAX_IMAGES = 30                # 20–30 recommended
SAVE_EVERY_N_FRAMES = 5        # Controls variation
# ----------------------------------------

dataset_dir = os.path.join("dataset", PERSON_NAME)
os.makedirs(dataset_dir, exist_ok=True)

cap = cv2.VideoCapture(CAMERA_INDEX)

count = len(os.listdir(dataset_dir))
frame_count = 0

print("[INFO] Press 'q' to quit early")

while count < MAX_IMAGES:
    ret, frame = cap.read()
    if not ret:
        continue

    frame_count += 1

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    face_locations = face_recognition.face_locations(rgb, model="hog")

    if len(face_locations) == 1 and frame_count % SAVE_EVERY_N_FRAMES == 0:
        top, right, bottom, left = face_locations[0]

        # Draw bounding box

        img_path = os.path.join(dataset_dir, f"{count:03}.jpg")
        cv2.imwrite(img_path, frame)
        print(f"[SAVED] {img_path}")
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)

        count += 1

    cv2.putText(frame, f"Images: {count}/{MAX_IMAGES}",
                (20, 40), cv2.FONT_HERSHEY_SIMPLEX,
                1, (0, 255, 0), 2)

    cv2.imshow("Dataset Capture", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()

print("[DONE] Dataset collection complete")
