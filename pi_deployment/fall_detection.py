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
from typing import Any, Callable, Iterable

import cv2
import numpy as np
from ultralytics import YOLO


@dataclass
class TrackHistory:
    samples: deque = field(default_factory=lambda: deque(maxlen=45))
    low_posture_frames: int = 0
    fall_candidate: bool = False
    last_seen_frame: int = -1
    alert_reported: bool = False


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


def _fall_state(
    history: TrackHistory,
    aspect: float,
    angle: float,
    hip_y: float,
    frame_index: int,
    window_frames: int = 45,
) -> bool:
    """Detect upright-to-horizontal descent and hold candidate through brief occlusion."""
    upright = math.isfinite(angle) and angle < 38.0 and aspect < 0.95
    horizontal = (math.isfinite(angle) and angle > 52.0) or aspect > 1.08
    history.samples.append((frame_index, hip_y, upright, horizontal))
    history.low_posture_frames = history.low_posture_frames + 1 if horizontal else 0

    recent_upright = [
        s for s in history.samples
        if s[2] and frame_index - s[0] <= window_frames
    ]
    descent = False
    if recent_upright and horizontal:
        # Require the hips to move down by 8% of frame height after standing.
        last_standing = recent_upright[-1]
        descent = hip_y - last_standing[1] >= 0.08

    # Two consecutive low/horizontal observations suppress single-frame noise.
    if descent and history.low_posture_frames >= 2:
        history.fall_candidate = True
    return history.fall_candidate


def _track_vector(observations: list[tuple[float, float, float, float]]) -> np.ndarray:
    """Keep feature order aligned with train_fall_model.FEATURE_NAMES."""
    arr = np.asarray(observations, dtype=float)
    aspect, angle, hip_y, pose_conf = arr.T
    finite = np.isfinite(angle)
    horizontal = (np.where(finite, angle > 52, False) | (aspect > 1.08))
    upright = finite & (angle < 38) & (aspect < 0.95)
    drops = np.diff(hip_y)
    transition = any(upright[i] and np.any(horizontal[i + 1:min(i + 5, len(horizontal))]) for i in range(len(horizontal)))
    return np.asarray([
        np.max(aspect), np.mean(aspect),
        np.max(angle[finite]) if finite.any() else 0.0,
        np.mean(angle[finite]) if finite.any() else 0.0,
        np.max(hip_y), np.mean(hip_y),
        max(float(np.max(drops)) if len(drops) else 0.0, 0.0),
        np.mean(horizontal), float(transition), np.mean(pose_conf),
    ], dtype=np.float32)


def detect_frames(
    frames: Iterable[np.ndarray],
    weights: str | Path = "yolo11n-pose.pt",
    fps: float = 25.0,
    output: str | Path | None = None,
    conf: float = 0.10,
    imgsz: int = 960,
    show: bool = False,
    classifier: str | Path | None = None,
    on_event: Callable[[dict[str, Any]], None] | None = None,
) -> list[dict[str, Any]]:
    """Process an iterable of camera/video frames and emit temporal alerts live.

    The callback fires as soon as the temporal detector sees a candidate. The
    clip-level classifier result is returned only after the frame iterable ends.
    """
    model = YOLO(str(weights))
    fps = max(float(fps), 1.0)
    writer = None
    output_path = Path(output) if output else None

    histories: dict[int, TrackHistory] = {}
    pose_observations: dict[int, list[tuple[float, float, float, float]]] = {}
    events: list[dict[str, Any]] = []
    frame_index = 0
    # Keep the upright-to-low search window at roughly 1.8 seconds even when
    # the live camera runs at a different frame rate than a video file.
    window_frames = max(2, int(round(fps * 1.8)))
    try:
        for frame in frames:
            if frame is None or frame.size == 0:
                continue
            height, width = frame.shape[:2]
            if output_path is not None and writer is None:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                writer = cv2.VideoWriter(
                    str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
                )
                if not writer.isOpened():
                    raise OSError(f"Could not create output video: {output_path}")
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
                    hist = histories.setdefault(
                        int(person_id),
                        TrackHistory(samples=deque(maxlen=window_frames)),
                    )
                    hist.last_seen_frame = frame_index
                    valid_conf = float(np.mean(point_conf[list((5, 6, 11, 12))])) if len(point_conf) > 12 else 0.0
                    if classifier is not None:
                        pose_observations.setdefault(int(person_id), []).append(
                            (aspect, angle, hip_y / max(height, 1), valid_conf)
                        )
                    is_fall = _fall_state(
                        hist, aspect, angle, hip_y / max(height, 1),
                        frame_index, window_frames=window_frames,
                    )
                    x1, y1, x2, y2 = map(int, box)
                    label = f"ID {person_id}: POSSIBLE FALL" if is_fall else f"ID {person_id}"
                    color = (0, 0, 255) if is_fall else (0, 220, 0)
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(annotated, label, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    if is_fall and not hist.alert_reported:
                        hist.alert_reported = True
                        event = {
                            "track_id": int(person_id),
                            "frame": frame_index,
                            "seconds": frame_index / fps,
                            "source": "temporal_fall_detector",
                        }
                        events.append(event)
                        # A camera stream can run indefinitely. Keep a useful
                        # recent event tail instead of retaining every alert.
                        if len(events) > 1000:
                            del events[:-1000]
                        if on_event is not None:
                            on_event(dict(event))
            # Drop vanished tracks after a short grace period so histories stay
            # bounded during an all-day camera session. The grace period also
            # tolerates temporary occlusion and tracker ID reuse.
            stale_after = max(window_frames * 3, int(round(fps * 5)))
            stale_ids = [
                track_id for track_id, history in histories.items()
                if history.last_seen_frame >= 0
                and frame_index - history.last_seen_frame > stale_after
            ]
            for track_id in stale_ids:
                histories.pop(track_id, None)
                if classifier is None:
                    pose_observations.pop(track_id, None)
            if writer:
                writer.write(annotated)
            if show:
                cv2.imshow("Multi-person fall screening", annotated)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            frame_index += 1
    finally:
        if writer:
            writer.release()
        if show:
            cv2.destroyAllWindows()
    if classifier and pose_observations:
        person_vectors = [_track_vector(v) for v in pose_observations.values() if v]
        clip_vector = np.max(person_vectors, axis=0) if person_vectors else np.zeros(10, np.float32)
        classifier_path = Path(classifier)
        if classifier_path.suffix.lower() in {".joblib", ".pkl"}:
            import joblib

            trained_model = joblib.load(classifier_path)
            probability = float(trained_model.predict_proba(clip_vector.reshape(1, -1))[0, 1])
        else:
            # Backward compatibility for the original NumPy logistic model.
            model_data = np.load(classifier_path)
            z = np.clip((clip_vector - model_data["mean"]) / model_data["scale"], -8, 8)
            probability = float(1.0 / (1.0 + np.exp(-np.clip(z @ model_data["weights"] + model_data["bias"], -30, 30))))
        temporal_candidate = any(event.get("track_id") is not None for event in events)
        classifier_vote = probability >= 0.5
        # Either a positive clip score or a detected upright-to-low transition
        # can flag a fall. Requiring both suppressed real falls with lower scores.
        prediction = "FALL" if classifier_vote or temporal_candidate else "NO FALL"
        events.append({
            "track_id": None,
            "frame": None,
            "seconds": None,
            "fall_probability": probability,
            "classifier_vote": "FALL" if classifier_vote else "NO FALL",
            "temporal_fall_candidate": temporal_candidate,
            "prediction": prediction,
            "decision_reason": (
                "Classifier score and temporal fall candidate both indicate FALL."
                if classifier_vote and temporal_candidate
                else "Temporal fall transition detected; classifier score was below threshold."
                if temporal_candidate
                else "Classifier score is above threshold; no temporal candidate was detected."
                if classifier_vote
                else "Classifier score is below threshold and no temporal fall candidate was detected."
            ),
            "source": "trained_clip_classifier",
        })
    return events


def detect_video(
    source: str | Path,
    weights: str | Path = "yolo11n-pose.pt",
    output: str | Path | None = None,
    conf: float = 0.10,
    imgsz: int = 960,
    show: bool = False,
    classifier: str | Path | None = None,
    on_event: Callable[[dict[str, Any]], None] | None = None,
) -> list[dict[str, Any]]:
    """Process a saved video sequentially; ``on_event`` reports candidates live."""
    source = Path(source)
    if not source.is_file():
        raise FileNotFoundError(f"Video not found: {source}")
    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise OSError(f"Could not open video: {source}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0

    def frames() -> Iterable[np.ndarray]:
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                yield frame
        finally:
            cap.release()

    try:
        return detect_frames(
            frames(), weights=weights, fps=fps, output=output, conf=conf,
            imgsz=imgsz, show=show, classifier=classifier, on_event=on_event,
        )
    finally:
        cap.release()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--weights", type=Path, default=Path("yolo11n-pose.pt"))
    parser.add_argument("--output", type=Path, default=Path("fall_detection_output.mp4"))
    parser.add_argument("--conf", type=float, default=0.10)
    parser.add_argument("--imgsz", type=int, default=960)
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--classifier", type=Path, default=None)
    args = parser.parse_args()
    events = detect_video(args.video, args.weights, args.output, args.conf, args.imgsz, args.show, args.classifier)
    print(f"Annotated video: {args.output}")
    print(f"Possible fall events: {events if events else 'none'}")
    print("This is a screening signal; review the annotated video for confirmation.")


if __name__ == "__main__":
    main()
