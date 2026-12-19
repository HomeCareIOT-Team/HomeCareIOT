"""Live-only pose screening. Thresholds are provisional and need Pi validation."""

from __future__ import annotations

import math
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


LIVE_SCREEN_VERSION = "4-forest"


@dataclass(frozen=True)
class PoseSample:
    t: float
    hip_y: float  # Fraction of image height
    height: float  # Fraction of image height
    aspect: float
    tilt: float
    # Box coordinates in units of image height, for short ID handoffs.
    box: tuple[float, float, float, float] | None = None
    pose_conf: float = 1.0
    head_y: float | None = None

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
    evidence: str = ""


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

    def reconnect(self, track_id: int, sample: PoseSample, confidence: float, single_track: bool) -> int | None:
        """Carry history over a brief ID change only for one nearby person."""
        if (not single_track or track_id in self.tracks or sample.box is None
                or confidence < self.person_conf):
            return None
        recent = [(old_id, track) for old_id, track in self.tracks.items()
                  if track.confirmed and 0 < sample.t - track.last_seen <= 1.2]
        if len(recent) != 1:
            return None
        old_id, track = recent[0]
        if not track.samples or track.samples[-1].box is None:
            return None
        old_box = track.samples[-1].box
        new_box = sample.box
        ax1, ay1, ax2, ay2 = old_box
        bx1, by1, bx2, by2 = new_box
        intersection = max(0, min(ax2, bx2) - max(ax1, bx1)) * max(0, min(ay2, by2) - max(ay1, by1))
        union = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - intersection
        iou = intersection / union if union > 0 else 0.0
        distance = math.hypot((ax1 + ax2 - bx1 - bx2) / 2, (ay1 + ay2 - by1 - by2) / 2)
        previous = track.samples[-1]
        # A rapid fall can move the box beyond the usual overlap gate while
        # the tracker is briefly occluded. Only bridge a single nearby person
        # with a clear standing-to-rotated change and downward hip motion.
        fall_handoff = (confidence >= 0.65 and previous.upright and sample.tilt >= 70
                        and sample.tilt - previous.tilt >= 45
                        and sample.height <= 0.65 * previous.height
                        and sample.hip_y - previous.hip_y >= 0.08 * previous.height
                        and distance <= 0.9 * previous.height
                        and sum(s.upright and sample.t - s.t <= 2.2 for s in track.samples) >= 2)
        if iou < 0.15 and distance > 0.35 * previous.height and not fall_handoff:
            return None
        self.tracks[track_id] = self.tracks.pop(old_id)
        return old_id

    def evidence(self, track_id: int) -> str:
        track = self.tracks.get(track_id)
        return track.evidence if track is not None else ""

    def update(self, track_id: int, sample: PoseSample, confidence: float, *,
               recovered: bool = False) -> tuple[bool, bool, str]:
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
        if confidence < self.person_conf * 0.55 and not (recovered and track.confirmed):
            return False, False, "weak detection"
        if not track.confirmed and confidence < self.person_conf:
            return False, False, "waiting for confident detection"

        track.last_seen = t
        track.evidence = ""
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
                height_ratio = sample.height / max(ref.height, 1e-6)
                tilt_change = sample.tilt - ref.tilt
                track.evidence = (f"dt {t - ref.t:.2f}s, hip change {drop:.2f}, "
                                  f"height ratio {height_ratio:.2f}, tilt change {tilt_change:.0f}")
                low = (sample.tilt >= 48 or sample.aspect >= 1.02
                       or sample.height <= 0.68 * ref.height)
                descended = drop >= max(0.16 * ref.height, 0.02)
                # A fall toward or away from the camera can rotate the torso
                # sharply while the apparent hip drop remains small.
                rotated = (sample.tilt >= 60 and sample.tilt - ref.tilt >= 35
                           and sample.height <= 0.80 * ref.height
                           and drop >= 0.02 * ref.height)
                upright_hits = sum(s.upright and 0.05 <= t - s.t <= 2.2 for s in track.samples)
                if low and (descended or rotated):
                    # A large, well-observed transition can be followed by
                    # occlusion. Alert on this strong evidence immediately.
                    strong = (confidence >= max(0.50, self.person_conf)
                              and sample.tilt >= 65 and sample.tilt - ref.tilt >= 40
                              and sample.height <= 0.72 * ref.height
                              and drop >= 0.16 * ref.height
                              and upright_hits >= 2)
                    # A sharp rotation can be the last usable pose before
                    # occlusion, even when the hip drop is partly foreshortened.
                    strong = strong or (confidence >= max(0.75, self.person_conf)
                                        and sample.tilt >= 75 and tilt_change >= 45
                                        and height_ratio <= 0.75 and drop >= 0.08 * ref.height
                                        and upright_hits >= 2)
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
    normalized_box = tuple(v / frame_height for v in (x1, y1, x2, y2))
    torso_conf = sum(float(point_conf[i]) for i in (5, 6, 11, 12)) / 4
    face = [float(points[i][1]) for i in valid if i < 5 and points[i][1] > 0]
    head = sum(face) / len(face) / frame_height if face else None
    return PoseSample(t, hy / frame_height, height / frame_height, width / height, tilt, normalized_box, torso_conf, head)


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
    forest=None,
    on_observation=None,
    adaptive: bool = False,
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
    model = YOLO(str(weights), task="pose")
    monitor = LiveFallMonitor(person_conf)
    if adaptive:
        from adaptive_pose import AdaptiveTracker
        tracker = AdaptiveTracker()
    next_debug = 0.0
    started = time.monotonic()
    processed = 0
    slow_warning = False
    last_status = None
    try:
        for frame in frames:
            if frame is None or frame.size == 0:
                continue
            now = clock()
            processed += 1
            monitor.prune(now)
            if adaptive:
                result = tracker.predict(model, frame, now, monitor, conf, imgsz)
            else:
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
            status = []
            if boxes is not None and len(boxes) and keypoints is not None:
                if boxes.id is None or keypoints.conf is None:
                    diagnostics.append("no tracked IDs or keypoint confidence")
                    status.append("no tracked IDs or keypoint confidence")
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
                            status.append((track_id, "insufficient pose"))
                            continue
                        old_id = None if adaptive else monitor.reconnect(track_id, sample, score, single_track=len(ids) == 1)
                        if old_id is not None:
                            if forest is not None:
                                forest.reconnect(old_id, track_id)
                            diagnostics.append(f"relinked ID {old_id} to {track_id}")
                            status.append((track_id, "relinked"))
                        accepted, alert, reason = monitor.update(track_id, sample, score, recovered=adaptive)
                        if forest is not None and monitor.tracks.get(track_id) is not None and monitor.tracks[track_id].last_seen == now:
                            probability, alert, forest_reason = forest.update(track_id, sample, alert)
                            reason = f"{forest_reason}, RF={probability:.2f}" if probability is not None else forest_reason
                        status.append((track_id, reason.split(", RF=")[0]))
                        diagnostics.append(f"ID {track_id} {score:.2f}: {reason} "
                                           f"(tilt {sample.tilt:.0f}, height {sample.height:.2f}, "
                                           f"hip {sample.hip_y:.2f}, aspect {sample.aspect:.2f}) "
                                           f"{monitor.evidence(track_id)}")
                        if accepted:
                            visible.append((i, track_id, box))
                            if on_observation:
                                on_observation(now, track_id, box, score, alert)
                        if alert and on_event is not None:
                            on_event({"track_id": track_id, "seconds": now,
                                      "fall_score": probability if forest is not None else None,
                                      "source": "rolling_forest" if forest is not None else "live_temporal_screen"})
            status = tuple(status)
            if debug and (now >= next_debug or status != last_status):
                rate = processed / max(time.monotonic() - started, 0.001)
                print(f"Live debug | t={now:.2f} | {rate:.1f} processed FPS | "
                      + (" | ".join(diagnostics) or "no tracked person"), flush=True)
                next_debug = now + max(0.01, debug_interval)
            last_status = status
            if show:
                annotated = (result[[item[0] for item in visible]].plot(
                    boxes=False, labels=False, kpt_line=True) if visible else frame.copy())
                for _, track_id, box in visible:
                    x1, y1, x2, y2 = map(int, box)
                    alert = forest.alert_visible(track_id, now) if forest is not None else monitor.alert_visible(track_id, now)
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
