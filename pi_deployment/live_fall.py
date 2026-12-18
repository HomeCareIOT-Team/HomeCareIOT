"""Live-only pose screening. Thresholds are provisional and need Pi validation."""

from __future__ import annotations

import math
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class PoseSample:
    t: float
    hip_y: float  # Fraction of image height
    height: float  # Fraction of image height
    aspect: float
    tilt: float

    @property
    def upright(self) -> bool:
        return self.tilt <= 35 and self.aspect < 1.05


@dataclass
class LiveTrack:
    samples: deque = field(default_factory=deque)
    high_hits: int = 0
    confirmed: bool = False
    last_seen: float = -math.inf
    pending_ref: PoseSample | None = None
    pending_at: float = 0.0
    pending_last: float = 0.0
    armed: bool = True
    upright_since: float | None = None
    alert_until: float = 0.0


class LiveFallMonitor:
    """Confirm tracks and look for a rapid standing-to-low transition per ID."""

    def __init__(self, person_conf: float = 0.45):
        if not 0 < person_conf <= 1:
            raise ValueError("person_conf must be in (0, 1]")
        self.person_conf = person_conf
        self.tracks: dict[int, LiveTrack] = {}

    def prune(self, now: float) -> None:
        for track_id, track in list(self.tracks.items()):
            if now - track.last_seen > 6:
                del self.tracks[track_id]

    def update(self, track_id: int, sample: PoseSample, confidence: float) -> tuple[bool, bool, str]:
        """Return visible, new alert, diagnostic reason. Times use a monotonic clock."""
        t = sample.t
        track = self.tracks.get(track_id)
        if track is not None and t - track.last_seen > 2.5:
            del self.tracks[track_id]
            track = None
        if track is None:
            if confidence < self.person_conf:
                return False, False, "weak new detection"
            track = self.tracks[track_id] = LiveTrack()
        if confidence < self.person_conf * 0.55:
            return False, False, "weak detection"
        if not track.confirmed and confidence < self.person_conf:
            return False, False, "waiting for confident detection"

        track.last_seen = t
        track.high_hits += 1
        if track.high_hits >= 2:
            track.confirmed = True
        while track.samples and t - track.samples[0].t > 3.0:
            track.samples.popleft()

        new_alert = False
        reason = "upright" if sample.upright else "no recent upright pose"
        if not track.confirmed:
            reason = "confirming track"
        elif not track.armed:
            reason = "alert latched; waiting for upright posture"
            if sample.upright:
                if track.upright_since is None:
                    track.upright_since = t
                elif t - track.upright_since >= 0.5:
                    track.armed = True
                    track.pending_ref = None
                    track.samples.clear()
                    reason = "rearmed"
            else:
                track.upright_since = None
        else:
            ref = track.pending_ref
            if ref is not None and (t - track.pending_last > 2.5 or t - track.pending_at > 2.5):
                ref = track.pending_ref = None
            if ref is None:
                ref = next((s for s in reversed(track.samples)
                            if s.upright and 0.05 <= t - s.t <= 2.2), None)
            if ref is not None:
                drop = sample.hip_y - ref.hip_y
                low = (sample.tilt >= 48 or sample.aspect >= 1.02
                       or sample.height <= 0.68 * ref.height)
                descended = drop >= max(0.16 * ref.height, 0.02)
                # A fall toward or away from the camera can rotate the torso
                # sharply while the apparent hip drop remains small.
                rotated = (sample.tilt >= 60 and sample.tilt - ref.tilt >= 35
                           and sample.height <= 0.80 * ref.height
                           and drop >= 0.02 * ref.height)
                if low and (descended or rotated):
                    # A large, well-observed transition can be followed by
                    # occlusion. Alert on this strong evidence immediately.
                    strong = (confidence >= max(0.50, self.person_conf)
                              and sample.tilt >= 65 and sample.tilt - ref.tilt >= 40
                              and sample.height <= 0.72 * ref.height
                              and drop >= 0.16 * ref.height
                              and sum(s.upright and 0.05 <= t - s.t <= 2.2
                                      for s in track.samples) >= 2)
                    if strong or (track.pending_ref is not None and t > track.pending_last):
                        track.armed = False
                        track.alert_until = t + 4.0
                        track.pending_ref = None
                        track.upright_since = None
                        new_alert = True
                        reason = "possible fall"
                    elif track.pending_ref is None:
                        track.pending_ref = ref
                        track.pending_at = t
                        track.pending_last = t
                        reason = "transition seen; confirming"
                else:
                    track.pending_ref = None
                    reason = "upright" if sample.upright else "insufficient descent or low posture"
            elif sample.upright:
                track.pending_ref = None
        track.samples.append(sample)
        return track.confirmed, new_alert, reason

    def alert_visible(self, track_id: int, now: float) -> bool:
        track = self.tracks.get(track_id)
        return track is not None and now < track.alert_until


def pose_sample(box, points, point_conf, frame_height: int, t: float) -> PoseSample | None:
    """Extract posture only when enough keypoints and torso joints are visible."""
    if len(points) < 17 or len(point_conf) < 17 or frame_height <= 0:
        return None
    valid = [i for i, c in enumerate(point_conf) if float(c) >= 0.25]
    shoulders = [i for i in (5, 6) if i in valid]
    hips = [i for i in (11, 12) if i in valid]
    if len(valid) < 5 or not shoulders or not hips:
        return None
    x1, y1, x2, y2 = map(float, box)
    width, height = x2 - x1, y2 - y1
    if width <= 1 or height <= 1:
        return None
    sx = sum(float(points[i][0]) for i in shoulders) / len(shoulders)
    sy = sum(float(points[i][1]) for i in shoulders) / len(shoulders)
    hx = sum(float(points[i][0]) for i in hips) / len(hips)
    hy = sum(float(points[i][1]) for i in hips) / len(hips)
    if math.hypot(hx - sx, hy - sy) < 3:
        return None
    tilt = math.degrees(math.atan2(abs(hx - sx), abs(hy - sy)))
    values = (hy, height, width, tilt)
    if not all(math.isfinite(v) for v in values):
        return None
    return PoseSample(t, hy / frame_height, height / frame_height, width / height, tilt)


def detect_live_frames(
    frames: Iterable,
    *,
    weights: str | Path,
    conf: float = 0.20,
    person_conf: float = 0.45,
    imgsz: int = 416,
    show: bool = False,
    debug: bool = False,
    debug_interval: float = 2.0,
    on_event=None,
    clock=None,
) -> None:
    """Run the live screen. Only confirmed tracks appear in the preview."""
    import cv2
    import torch
    from ultralytics import YOLO

    if not 0 < conf <= person_conf <= 1:
        raise ValueError("Use 0 < conf <= person_conf <= 1")
    # Avoid CPU oversubscription on the Pi during preprocessing and inference.
    cv2.setNumThreads(1)
    torch.set_num_threads(2)
    live_clock = clock is None
    clock = clock or time.monotonic
    model = YOLO(str(weights))
    monitor = LiveFallMonitor(person_conf)
    next_debug = 0.0
    started = time.monotonic()
    processed = 0
    slow_warning = False
    try:
        for frame in frames:
            if frame is None or frame.size == 0:
                continue
            now = clock()
            processed += 1
            monitor.prune(now)
            result = model.track(frame, persist=True, tracker="bytetrack.yaml", classes=[0],
                                 conf=conf, iou=0.55, imgsz=imgsz, verbose=False)[0]
            elapsed = time.monotonic() - started
            if live_clock and debug and not slow_warning and processed >= 5 and elapsed > 5 and processed / elapsed < 2:
                print("Warning: processing is below 2 FPS; brief falls may be missed. "
                      "Try a smaller --imgsz and check camera framing.", flush=True)
                slow_warning = True
            boxes, keypoints = result.boxes, result.keypoints
            visible = []
            diagnostics = []
            if boxes is not None and len(boxes) and keypoints is not None:
                if boxes.id is None or keypoints.conf is None:
                    diagnostics.append("no tracked IDs or keypoint confidence")
                else:
                    ids = boxes.id.int().cpu().tolist()
                    scores = boxes.conf.cpu().tolist()
                    coords = boxes.xyxy.cpu().tolist()
                    points = keypoints.xy.cpu().tolist()
                    point_scores = keypoints.conf.cpu().tolist()
                    for i, (track_id, score, box, pts, pc) in enumerate(zip(ids, scores, coords, points, point_scores)):
                        sample = pose_sample(box, pts, pc, frame.shape[0], now)
                        if sample is None:
                            diagnostics.append(f"ID {track_id} {score:.2f}: insufficient pose")
                            continue
                        accepted, alert, reason = monitor.update(track_id, sample, score)
                        diagnostics.append(f"ID {track_id} {score:.2f}: {reason} "
                                           f"(tilt {sample.tilt:.0f}, height {sample.height:.2f}, "
                                           f"hip {sample.hip_y:.2f}, aspect {sample.aspect:.2f})")
                        if accepted:
                            visible.append((i, track_id, box))
                        if alert and on_event is not None:
                            on_event({"track_id": track_id, "seconds": now,
                                      "source": "live_temporal_screen"})
            if debug and now >= next_debug:
                rate = processed / max(time.monotonic() - started, 0.001)
                print(f"Live debug | t={now:.2f} | {rate:.1f} processed FPS | "
                      + (" | ".join(diagnostics) or "no tracked person"), flush=True)
                next_debug = now + max(0.01, debug_interval)
            if show:
                annotated = (result[[item[0] for item in visible]].plot(
                    boxes=False, labels=False, kpt_line=True) if visible else frame.copy())
                for _, track_id, box in visible:
                    x1, y1, x2, y2 = map(int, box)
                    alert = monitor.alert_visible(track_id, now)
                    color = (0, 0, 255) if alert else (0, 220, 0)
                    label = f"ID {track_id}: POSSIBLE FALL" if alert else f"ID {track_id}"
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(annotated, label, (max(0, x1), max(20, y1 - 8)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
                if not visible:
                    cv2.putText(annotated, "No confirmed person", (10, 25),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 220, 255), 2)
                cv2.imshow("Live fall screening", annotated)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        if show:
            cv2.destroyAllWindows()
