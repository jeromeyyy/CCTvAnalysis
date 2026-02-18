from ultralytics import YOLO
import cv2
import time

# Load model
model = YOLO("yolov8n.pt")


def detect_objects():

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Camera not opened")
        return []

    ret, frame = cap.read()

    cap.release()

    if not ret:
        print("Frame not captured")
        return []

    results = model(frame)

    events = []

    for r in results:

        for box in r.boxes:

            cls = int(box.cls[0])
            name = model.names[cls]
            conf = float(box.conf[0])

            if name in ["person", "car", "motorcycle", "truck"]:

                event = {

                    "event_type": "intrusion",

                    "confidence": conf,

                    "timestamp": time.time(),

                    "camera_id": "cam_1",

                    "tenant_id": "school_1"

                }

                events.append(event)

    return events
