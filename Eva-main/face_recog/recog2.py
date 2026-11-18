import face_recognition
import cv2
import os
import numpy as np

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Point
from std_msgs.msg import String
from std_msgs.msg import UInt16


# ---------------- ROS2 NODE ---------------- #
class FacePublisher(Node):
    def __init__(self):
        super().__init__('face_publisher')
        self.servo_pub = self.create_publisher(UInt16, 'neck_angle', 10)
        self.name_pub = self.create_publisher(String, 'face_name', 10)

    def publish_servo(self, angle):
        msg = UInt16()
        msg.data = int(angle)
        self.servo_pub.publish(msg)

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


# ---------------- SERVO MAPPING ---------------- #
OFFSET_MIN = -270
OFFSET_MAX = 270
SERVO_MIN  = 130
SERVO_MAX  = 50
SERVO_CENTER = int(np.interp(0, [OFFSET_MIN, OFFSET_MAX], [SERVO_MIN, SERVO_MAX]))  # = 90

THRESHOLD = 0.48


# ---------------- CAMERA ---------------- #
cap = cv2.VideoCapture(4)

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

    # Initialize defaults
    offset_x = 0
    offset_y = 0
    servo_angle = SERVO_CENTER

    # No face → publish center servo angle
    if len(face_locations) == 0:
        node.publish_servo(SERVO_CENTER)
        node.publish_name("None")

    for face_encoding, face_location in zip(face_encodings, face_locations):
        distances = face_recognition.face_distance(known_encodings, face_encoding)
        best_idx = np.argmin(distances)
        best_distance = distances[best_idx]

        name = "Unknown"
        if best_distance < THRESHOLD:
            name = known_names[best_idx]

        top, right, bottom, left = face_location

        face_x = (left + right) // 2
        face_y = (top + bottom) // 2

        offset_x = face_x - center_x
        offset_y = face_y - center_y

        if name == "Unknown":
            # Unknown face → hold center
            servo_angle = SERVO_CENTER
        else:
            # Map offset_x → servo angle, clamped to [SERVO_MIN, SERVO_MAX]
            servo_angle = int(np.interp(
                offset_x,
                [OFFSET_MIN, OFFSET_MAX],
                [SERVO_MIN, SERVO_MAX]
            ))

        node.publish_servo(servo_angle)
        node.publish_name(name)

        # Draw
        color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
        cv2.circle(frame, (face_x, face_y), 5, (0, 0, 255), -1)
        cv2.putText(
            frame,
            f"{name} ({best_distance:.2f})",
            (left, top - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            color,
            2,
        )

    # -------- DISPLAY ON SCREEN -------- #
    cv2.putText(frame, f"offset_x:    {offset_x}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
    cv2.putText(frame, f"offset_y:    {offset_y}", (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
    cv2.putText(frame, f"servo_angle: {servo_angle}", (10, 90),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

    # Crosshair at frame center
    cv2.drawMarker(frame, (center_x, center_y), (200, 200, 200),
                   cv2.MARKER_CROSS, 20, 1)

    cv2.imshow("Face Recognition", frame)

    if cv2.waitKey(1) == 27:
        break


# ---------------- CLEANUP ---------------- #
cap.release()
cv2.destroyAllWindows()
node.destroy_node()
rclpy.shutdown()
