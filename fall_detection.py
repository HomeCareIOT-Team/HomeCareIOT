"""Multi-person pose tracking and fall-event screening for video clips.

This is a temporal fall *screening* rule, not a clinically validated model.
It tracks every person returned by YOLO pose, retains visible skeletons, and
flags a transition from an upright posture to a low, horizontal posture.
"""

from __future__ import annotations

import argparse
import math
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from ultralytics import YOLO


@dataclass
class TrackHistory:
    samples: deque = field(default_factory=lambda: deque(maxlen=45))
    low_posture_frames: int = 0
    fall_candidate: bool = False


def _posture(box: np.ndarray, keypoints: np.ndarray, keypoint_conf: np.ndarray) -> tuple[float, float, float]:
    """Return box aspect, torso angle from vertical, and normalized hip y."""
    x1, y1, x2, y2 = map(float, box)
    width, height = max(x2 - x1, 1.0), max(y2 - y1, 1.0)
    aspect = width / height

    # COCO pose indices: shoulders 5/6, hips 11/12.
    needed = (5, 6, 11, 12)
    if any(i >= len(keypoints) or keypoint_conf[i] < 0.12 for i in needed):
        return aspect, math.nan, (y1 + y2) / 2.0
    shoulders = (keypoints[5, :2] + keypoints[6, :2]) / 2.0
    hips = (keypoints[11, :2] + keypoints[12, :2]) / 2.0
    dx, dy = float(hips[0] - shoulders[0]), float(hips[1] - shoulders[1])
    angle = math.degrees(math.atan2(abs(dx), max(abs(dy), 1e-4)))
    return aspect, angle, float(hips[1])


def _fall_state(history: TrackHistory, aspect: float, angle: float, hip_y: float, frame_index: int) -> bool:
    """Detect upright-to-horizontal descent and hold candidate through brief occlusion."""
    upright = math.isfinite(angle) and angle < 38.0 and aspect < 0.95
    horizontal = (math.isfinite(angle) and angle > 52.0) or aspect > 1.08
    history.samples.append((frame_index, hip_y, upright, horizontal))
    history.low_posture_frames = history.low_posture_frames + 1 if horizontal else 0

    recent_upright = [s for s in history.samples if s[2] and frame_index - s[0] <= 45]
    descent = False
    if recent_upright and horizontal:
        # Require the hips to move down by 8% of frame height after standing.
        last_standing = recent_upright[-1]
        descent = hip_y - last_standing[1] >= 0.08

    # Two consecutive low/horizontal observations suppress single-frame noise.
    if descent and history.low_posture_frames >= 2:
        history.fall_candidate = True
    return history.fall_candidate


def detect_video(
    source: str | Path,
    weights: str | Path = "yolo11n-pose.pt",
    output: str | Path | None = None,
    conf: float = 0.10,
    imgsz: int = 960,
    show: bool = False,
) -> list[dict[str, Any]]:
    """Track all people, render all poses, and return possible fall events."""
    source = Path(source)
    if not source.is_file():
        raise FileNotFoundError(f"Video not found: {source}")
    model = YOLO(str(weights))
    cap = cv2.VideoCapture(str(source))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    writer = None
    if output:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        writer = cv2.VideoWriter(str(output), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
        if not writer.isOpened():
            cap.release()
            raise OSError(f"Could not create output video: {output}")

    histories: dict[int, TrackHistory] = {}
    events: list[dict[str, Any]] = []
    frame_index = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            # ByteTrack keeps identities across frames. Low confidence and larger
            # input help retain partially occluded people in group scenes.
            result = model.track(
                frame,
                persist=True,
                tracker="bytetrack.yaml",
                classes=[0],
                conf=conf,
                iou=0.55,
                imgsz=imgsz,
                verbose=False,
            )[0]
            annotated = result.plot(boxes=True, labels=True, kpt_line=True)
            boxes = result.boxes
            if boxes is not None and len(boxes) and result.keypoints is not None:
                ids = boxes.id
                ids = ids.int().cpu().tolist() if ids is not None else list(range(len(boxes)))
                xyxy = boxes.xyxy.cpu().numpy()
                kpts = result.keypoints.xy.cpu().numpy()
                kconf = result.keypoints.conf
                kconf = kconf.cpu().numpy() if kconf is not None else np.ones(kpts.shape[:2])
                for person_id, box, points, point_conf in zip(ids, xyxy, kpts, kconf):
                    aspect, angle, hip_y = _posture(box, points, point_conf)
                    hist = histories.setdefault(int(person_id), TrackHistory())
                    is_fall = _fall_state(hist, aspect, angle, hip_y / max(height, 1), frame_index)
                    x1, y1, x2, y2 = map(int, box)
                    label = f"ID {person_id}: POSSIBLE FALL" if is_fall else f"ID {person_id}"
                    color = (0, 0, 255) if is_fall else (0, 220, 0)
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(annotated, label, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    if is_fall and not any(e["track_id"] == int(person_id) for e in events):
                        events.append({"track_id": int(person_id), "frame": frame_index, "seconds": frame_index / max(fps, 1.0)})
            if writer:
                writer.write(annotated)
            if show:
                cv2.imshow("Multi-person fall screening", annotated)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            frame_index += 1
    finally:
        cap.release()
        if writer:
            writer.release()
        if show:
            cv2.destroyAllWindows()
    return events


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--weights", type=Path, default=Path("yolo11n-pose.pt"))
    parser.add_argument("--output", type=Path, default=Path("fall_detection_output.mp4"))
    parser.add_argument("--conf", type=float, default=0.10)
    parser.add_argument("--imgsz", type=int, default=960)
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    events = detect_video(args.video, args.weights, args.output, args.conf, args.imgsz, args.show)
    print(f"Annotated video: {args.output}")
    print(f"Possible fall events: {events if events else 'none'}")
    print("This is a screening signal; review the annotated video for confirmation.")


if __name__ == "__main__":
    main()
