"""Run the fall-screening frame pipeline on a Raspberry Pi CSI camera.

The trained clip forest scores rolling windows of pose features. Motion evidence
and repeated positive scores are required for a possible-fall alert.
"""

from __future__ import annotations

import argparse
import time
from threading import Condition, Thread
from pathlib import Path
from typing import Iterator

import numpy as np

from live_fall import LIVE_SCREEN_VERSION, detect_live_frames
from fall_alarm import FallAlarm
from window_fall import RollingForest


ROOT = Path(__file__).resolve().parent
NCNN_WEIGHTS = ROOT / "routine_notebooks" / "yolo11n-pose_ncnn_model"
PYTORCH_WEIGHTS = ROOT / "routine_notebooks" / "yolo11n-pose.pt"


def _default_weights() -> Path:
    """Prefer the Pi-optimized export and retain a fallback for desktop tests."""
    return NCNN_WEIGHTS if NCNN_WEIGHTS.is_dir() else PYTORCH_WEIGHTS


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-alarm", action="store_true",
                        help="Play the six-second fall alarm once without opening the camera")
    parser.add_argument(
        "--weights",
        type=Path,
        default=None,
        help="YOLO pose .pt file or NCNN model directory (adaptive prefers the 320 export)",
    )
    parser.add_argument("--width", type=int, default=640, help="Camera frame width")
    parser.add_argument("--height", type=int, default=480, help="Camera frame height")
    parser.add_argument("--fps", type=float, default=10.0, help="Requested camera frame rate")
    parser.add_argument("--imgsz", type=int, default=None, help="YOLO inference size (adaptive 320, otherwise 416)")
    parser.add_argument("--conf", type=float, default=0.20, help="Minimum tracker detection confidence")
    parser.add_argument("--person-conf", type=float, default=0.45,
                        help="Confidence required to confirm a new person track")
    parser.add_argument("--classifier", type=Path, default=ROOT / "fall_detection_output" / "fall_random_forest_live.npz")
    parser.add_argument("--rf-threshold", type=float, default=0.5)
    parser.add_argument("--rules-only", action="store_true", help="Run the previous temporal rule without the forest")
    parser.add_argument("--temporal-model", type=Path, help="Opt into the experimental two-second forest")
    parser.add_argument("--benchmark", type=int, default=0, help="Stop after N processed frames and report timing")
    parser.add_argument("--latest", action="store_true", help="Use a one-frame capture buffer and skip stale frames")
    parser.add_argument("--adaptive", action="store_true",
                        help="Experimental low-confidence recovery for confirmed people instead of ByteTrack")
    parser.add_argument("--debug", action="store_true", help="Print screening changes and periodic diagnostics")
    parser.add_argument(
        "--show",
        action="store_true",
        help="Show annotated frames on a Raspberry Pi desktop display",
    )
    args = parser.parse_args()
    small = ROOT / "routine_notebooks" / "yolo11n-pose320_ncnn_model"
    if args.weights is None:
        args.weights = small if args.adaptive and small.is_dir() else _default_weights()
    if args.imgsz is None:
        args.imgsz = 320 if args.adaptive else 416
    return args


class Latest:
    """Capture on a worker, keeping at most one unconsumed frame."""
    def __init__(self, camera):
        self.camera = camera
        self.ready = Condition()
        self.item = self.error = None
        self.skipped = 0
        self.done = False
        self.worker = Thread(target=self.capture, daemon=True)

    def capture(self):
        try:
            while not self.done:
                frame = self.camera.capture_array("main")
                with self.ready:
                    self.skipped += int(self.item is not None)
                    self.item = frame, time.monotonic()
                    self.ready.notify()
        except Exception as error:
            with self.ready:
                self.error = error
                self.ready.notify()

    def get(self):
        with self.ready:
            if not self.ready.wait_for(lambda: self.item is not None or self.error, timeout=5):
                raise TimeoutError("No camera frame for five seconds")
            if self.error:
                raise self.error
            item, self.item = self.item, None
            return item


def main() -> None:
    args = parse_args()
    alarm = FallAlarm()
    if args.test_alarm:
        print("HOMECARE_ALARM_V1", flush=True)
        print("Playing a six-second alarm on the Pi's default audio output.", flush=True)
        if not alarm.play():
            raise SystemExit(1)
        print("Playback finished. Confirm that you heard the alarm at the speaker.")
        return
    if args.benchmark and args.benchmark < 7:
        raise ValueError("Benchmark needs at least seven frames for warmup and measurement")
    weights = args.weights if args.weights.is_absolute() else ROOT / args.weights
    if not weights.exists():
        raise FileNotFoundError(
            f"Pose weights not found: {weights}\n"
            "Copy routine_notebooks/yolo11n-pose_ncnn_model/ to the same path on the Pi, "
            "or pass its path with --weights."
        )
    if args.width < 160 or args.height < 120 or not 1 <= args.fps <= 30:
        raise ValueError("Use width >= 160, height >= 120, and an FPS from 1 to 30.")
    if not 0 < args.conf <= args.person_conf <= 1:
        raise ValueError("Use 0 < --conf <= --person-conf <= 1.")
    classifier = args.classifier if args.classifier.is_absolute() else ROOT / args.classifier
    if args.temporal_model:
        if args.rules_only:
            raise ValueError("Choose only one screening mode")
        from temporal_forest import TemporalForest
        classifier = args.temporal_model
        forest = TemporalForest(classifier)
        print(f"Experimental temporal model enabled, cutoff {forest.threshold:.2f}")
    else:
        forest = None if args.rules_only else RollingForest.load(classifier, threshold=args.rf_threshold)

    try:
        from picamera2 import Picamera2
    except ImportError as exc:
        raise SystemExit(
            "Picamera2 is missing. On Raspberry Pi OS install it with "
            "'sudo apt install -y python3-picamera2', then use a Python environment "
            "that can see system packages."
        ) from exc

    frame_duration_us = int(round(1_000_000 / args.fps))
    camera = Picamera2()
    camera_config = camera.create_video_configuration(
        main={"size": (args.width, args.height), "format": "RGB888"},
        controls={"FrameDurationLimits": (frame_duration_us, frame_duration_us)},
        buffer_count=4,
        queue=False,
    )
    camera.configure(camera_config)

    latest = Latest(camera) if args.latest else None
    timings = []
    captured = 0.
    def camera_frames() -> Iterator[np.ndarray]:
        nonlocal captured
        if latest:
            latest.worker.start()
        while not args.benchmark or len(timings) < args.benchmark:
            frame, captured = latest.get() if latest else (camera.capture_array("main"), time.monotonic())
            yield frame
            if args.benchmark:
                timings.append((captured, time.monotonic()))

    def report_possible_fall(event: dict) -> None:
        print("HOMECARE_ALARM_V1", flush=True)
        alarm.trigger()
        elapsed = time.monotonic() - started
        print(
            f"\nPOSSIBLE FALL (camera session {elapsed:.1f}s) "
            f"(person track {event['track_id']}, RF score {event.get('fall_score')}). Check the person immediately.",
            flush=True,
        )

    started = time.monotonic()
    camera.start()
    print(f"Live screening version: {'experimental temporal' if args.temporal_model else LIVE_SCREEN_VERSION}", flush=True)
    print(f"Camera screening started: {args.width}x{args.height} at ~{args.fps:g} FPS")
    print(f"Pose weights: {weights}")
    if alarm.players:
        print("Local fall alarm enabled (6 seconds). Use --test-alarm to check the speaker.")
    print("Tracking: experimental adaptive" if getattr(args, "adaptive", False) else "Tracking: ByteTrack")
    print(f"Rolling forest: {classifier if forest is not None else 'disabled'}", flush=True)
    print("Press Ctrl+C to stop. Alerts are screening signals; verify the scene.")
    if args.show:
        print("Annotated preview enabled; press q in its window or Ctrl+C to stop.")
    if weights.suffix.lower() == ".pt":
        print(
            "WARNING: running .pt weights on a Pi 4 may be slow; "
            "the NCNN export is preferred.",
            flush=True,
        )

    try:
        detect_live_frames(
            camera_frames(),
            weights=weights,
            conf=args.conf,
            person_conf=args.person_conf,
            imgsz=args.imgsz,
            show=args.show,
            debug=args.debug,
            on_event=report_possible_fall,
            forest=forest,
            adaptive=getattr(args, "adaptive", False),
            clock=(lambda: captured) if latest else None,
        )
    except KeyboardInterrupt:
        print("\nCamera screening stopped.")
    finally:
        if latest:
            latest.done = True
            if latest.worker.is_alive():
                latest.worker.join(timeout=2)
        camera.stop()
        if len(timings)>6:
            delays = np.array([end-start for start,end in timings[5:]]) * 1000
            rate = len(delays)/(timings[-1][1]-timings[4][1])
            print(f"After five warmup frames: {rate:.2f} processed FPS, frame delivery to completion "
                  f"median {np.median(delays):.1f} ms, p95 {np.percentile(delays,95):.1f} ms")
            if latest:
                print(f"Overwritten frames including warmup: {latest.skipped}")


if __name__ == "__main__":
    main()
