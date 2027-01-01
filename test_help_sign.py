"""Test the help sign (open palm) with your webcam. Press q to quit.

Install:  pip install mediapipe opencv-python
Run:      python test_help_sign.py
"""
import os
import time
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

MODEL = "gesture_recognizer.task"
URL = ("https://storage.googleapis.com/mediapipe-models/gesture_recognizer/"
       "gesture_recognizer/float16/latest/gesture_recognizer.task")

if not os.path.exists(MODEL):
    print("Downloading the trained model...")
    urllib.request.urlretrieve(URL, MODEL)

options = vision.GestureRecognizerOptions(
    base_options=BaseOptions(model_asset_path=MODEL),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=2)

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise SystemExit("Could not open the camera.")

start, last_seen = None, 0.0

with vision.GestureRecognizer.create_from_options(options) as recognizer:
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        now = time.monotonic()
        image = mp.Image(image_format=mp.ImageFormat.SRGB,
                         data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        result = recognizer.recognize_for_video(image, int(now * 1000))

        label, score = "No hand", 0.0
        palm = False
        for gestures in result.gestures:
            top = gestures[0]
            label, score = top.category_name, top.score
            if label == "Open_Palm" and score > 0.6:
                palm = True
                break

        if palm:
            if start is None or now - last_seen > 0.4:
                start = now
            last_seen = now
        elif now - last_seen > 0.4:
            start = None

        held = now - start if start is not None else 0.0
        if held >= 2.0:
            text, color = "HELP DETECTED", (0, 0, 255)
        else:
            text, color = f"{label} {score:.2f}  held {held:.1f}s", (0, 255, 0)

        h, w = frame.shape[:2]
        bones = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(5,9),(9,10),
                 (10,11),(11,12),(9,13),(13,14),(14,15),(15,16),(13,17),
                 (0,17),(17,18),(18,19),(19,20)]
        for hand in result.hand_landmarks:
            pts = [(int(p.x * w), int(p.y * h)) for p in hand]
            for a, b in bones:
                cv2.line(frame, pts[a], pts[b], (255, 255, 255), 2)
            for pt in pts:
                cv2.circle(frame, pt, 4, (0, 0, 255), -1)
            xs, ys = zip(*pts)
            cv2.rectangle(frame, (min(xs) - 15, min(ys) - 15),
                          (max(xs) + 15, max(ys) + 15), (0, 255, 0), 2)

        cv2.putText(frame, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX,
                    1, color, 2)
        cv2.imshow("Help sign test", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()
