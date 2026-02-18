import cv2
import face_recognition
import os
import time
import numpy as np

# ==============================
# CONFIGURATION
# ==============================

KNOWN_FACES_DIR = "../home_data/known_faces"
VIDEO_SOURCE = 0
TOLERANCE = 0.5              # Lower = stricter matching
FRAME_SKIP = 3               # Process every 3rd frame
ALERT_COOLDOWN = 5           # Seconds between alerts
SNAPSHOT_DIR = "../home_data/snapshots"

os.makedirs(SNAPSHOT_DIR, exist_ok=True)

# ==============================
# LOAD KNOWN FACES
# ==============================

known_encodings = []
known_names = []

if not os.path.exists(KNOWN_FACES_DIR):
    print("❌ Known faces directory not found!")
    exit()

for file in os.listdir(KNOWN_FACES_DIR):
    path = os.path.join(KNOWN_FACES_DIR, file)

    if not file.lower().endswith((".jpg", ".jpeg", ".png")):
        continue

    image = face_recognition.load_image_file(path)
    encodings = face_recognition.face_encodings(image)

    if encodings:
        known_encodings.append(encodings[0])
        known_names.append(os.path.splitext(file)[0])

if not known_encodings:
    print("⚠ No known faces loaded!")

print("✅ Loaded known faces:", known_names)

# ==============================
# VIDEO SOURCE
# ==============================

cap = cv2.VideoCapture(VIDEO_SOURCE)

if not cap.isOpened():
    print("⚠ Camera failed, switching to video file")
    cap = cv2.VideoCapture("../sample_video.mp4")

if not cap.isOpened():
    print("❌ No valid video source found")
    exit()

# ==============================
# MAIN LOOP
# ==============================

frame_count = 0
last_alert_time = 0

while True:
    ret, frame = cap.read()
    if not ret:
        print("❌ Failed to grab frame")
        break

    frame_count += 1

    # Skip frames for performance
    if frame_count % FRAME_SKIP != 0:
        continue

    # Resize for faster processing
    small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
    rgb_small = small_frame[:, :, ::-1]

    # Detect faces
    face_locations = face_recognition.face_locations(rgb_small)
    face_encodings = face_recognition.face_encodings(rgb_small, face_locations)

    for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):

        # Scale back up since frame was resized
        top *= 2
        right *= 2
        bottom *= 2
        left *= 2

        name = "Unknown"

        if known_encodings:
            face_distances = face_recognition.face_distance(known_encodings, face_encoding)
            best_match_index = np.argmin(face_distances)

            if face_distances[best_match_index] < TOLERANCE:
                name = known_names[best_match_index]

        # Draw bounding box
        color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)

        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
        cv2.putText(frame, name, (left, top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

        # Unknown visitor alert with cooldown
        if name == "Unknown":
            current_time = time.time()

            if current_time - last_alert_time > ALERT_COOLDOWN:
                print("🚨 UNKNOWN VISITOR DETECTED")

                # Save snapshot
                timestamp = int(current_time)
                snapshot_path = os.path.join(SNAPSHOT_DIR, f"unknown_{timestamp}.jpg")
                cv2.imwrite(snapshot_path, frame)

                print(f"📸 Snapshot saved: {snapshot_path}")

                last_alert_time = current_time

    cv2.imshow("Home Face Recognition", frame)

    if cv2.waitKey(1) & 0xFF == 27:  # ESC to exit
        break

# ==============================
# CLEANUP
# ==============================

cap.release()
cv2.destroyAllWindows()
print("✅ System stopped cleanly")
