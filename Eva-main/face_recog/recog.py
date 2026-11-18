# import face_recognition
# import cv2
# import os
# import numpy as np


# known_encodings = []
# known_names = []

# dataset_path = "dataset"

# for person in os.listdir(dataset_path):
#     person_folder = os.path.join(dataset_path, person)

#     for img_name in os.listdir(person_folder):
#         img_path = os.path.join(person_folder, img_name)

#         image = face_recognition.load_image_file(img_path)
#         encodings = face_recognition.face_encodings(image)

#         if len(encodings) == 1:
#             known_encodings.append(encodings[0])
#             known_names.append(person)

# print("Training complete!")
# print("Total encodings:", len(known_encodings))

# cap = cv2.VideoCapture(4)

# THRESHOLD = 0.48        # tighter = fewer false positives
# MARGIN = 0.05           # ambiguity margin

# while True:
#     ret, frame = cap.read()
#     if not ret:
#         continue

#     rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

#     face_locations = face_recognition.face_locations(rgb_frame)
#     face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

#     for face_encoding, face_location in zip(face_encodings, face_locations):

#         # Compute distances to all known faces
#         distances = face_recognition.face_distance(known_encodings, face_encoding)

#         best_idx = np.argmin(distances)
#         best_distance = distances[best_idx]

#         name = "Unknown"

#         # Optional ambiguity check (recommended)
#         sorted_distances = np.sort(distances)
#         if (
#             best_distance < THRESHOLD
#             and len(sorted_distances) > 1
#             # and (sorted_distances[1] - sorted_distances[0]) > MARGIN
#         ):
#             name = known_names[best_idx]

#         top, right, bottom, left = face_location

#         cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
#         cv2.putText(
#             frame,
#             f"{name} ({best_distance:.2f})",
#             (left, top - 10),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.9,
#             (0, 255, 0),
#             2,
#         )

#     cv2.imshow("Face Recognition", frame)

#     if cv2.waitKey(1) == 27:
#         break

# cap.release()
# cv2.destroyAllWindows()


import face_recognition
import cv2
import os
import numpy as np

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Point
from std_msgs.msg import String


# ---------------- ROS2 NODE ---------------- #
class FacePublisher(Node):
    def __init__(self):
        super().__init__('face_publisher')

        self.offset_pub = self.create_publisher(Point, 'face_offset', 10)
        self.name_pub = self.create_publisher(String, 'face_name', 10)

    def publish_offset(self, x, y):
        msg = Point()
        msg.x = float(x)
        msg.y = float(y)
        msg.z = 0.0
        self.offset_pub.publish(msg)

    def publish_name(self, name):
        msg = String()
        msg.data = name
        self.name_pub.publish(msg)


# ---------------- TRAINING ---------------- #
known_encodings = []
known_names = []

dataset_path = "dataset"

for person in os.listdir(dataset_path):
    person_folder = os.path.join(dataset_path, person)

    for img_name in os.listdir(person_folder):
        img_path = os.path.join(person_folder, img_name)

        image = face_recognition.load_image_file(img_path)
        encodings = face_recognition.face_encodings(image)

        if len(encodings) == 1:
            known_encodings.append(encodings[0])
            known_names.append(person)

print("Training complete!")
print("Total encodings:", len(known_encodings))


# ---------------- ROS INIT ---------------- #
rclpy.init()
node = FacePublisher()


# ---------------- CAMERA ---------------- #
cap = cv2.VideoCapture(4)

THRESHOLD = 0.48


while rclpy.ok():
    ret, frame = cap.read()
    if not ret:
        continue

    height, width = frame.shape[:2]
    center_x = width // 2
    center_y = height // 2

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    face_locations = face_recognition.face_locations(rgb_frame)
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
    if len(face_locations) == 0:
        node.publish_offset(0, 0)
        node.publish_name("None")
    for face_encoding, face_location in zip(face_encodings, face_locations):

        distances = face_recognition.face_distance(known_encodings, face_encoding)

        best_idx = np.argmin(distances)
        best_distance = distances[best_idx]

        name = "Unknown"

        if best_distance < THRESHOLD:
            name = known_names[best_idx]

        top, right, bottom, left = face_location

        # -------- CENTER OF FACE -------- #
        face_x = (left + right) // 2
        face_y = (top + bottom) // 2

        # -------- OFFSET FROM FRAME CENTER -------- #
        offset_x = face_x - center_x
        offset_y = face_y - center_y

        # -------- ROS PUBLISH -------- #
        node.publish_offset(offset_x, offset_y)
        node.publish_name(name)

        # -------- DRAW -------- #
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.circle(frame, (face_x, face_y), 5, (0, 0, 255), -1)

        cv2.putText(
            frame,
            f"{name} ({best_distance:.2f})",
            (left, top - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 255, 0),
            2,
        )

    cv2.imshow("Face Recognition", frame)

    if cv2.waitKey(1) == 27:
        break


# ---------------- CLEANUP ---------------- #
cap.release()
cv2.destroyAllWindows()
node.destroy_node()
rclpy.shutdown()