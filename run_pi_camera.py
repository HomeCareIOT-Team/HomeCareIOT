"""Run the fall-screening frame pipeline on a Raspberry Pi CSI camera.

This produces immediate temporal "POSSIBLE FALL" alerts. The trained Random
Forest in this project is clip-level and is intentionally not used on an
unbounded live stream.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Iterator

import numpy as np

from live_fall import LIVE_SCREEN_VERSION, detect_live_frames


ROOT = Path(__file__).resolve().parent
NCNN_WEIGHTS = ROOT / "routine_notebooks" / "yolo11n-pose_ncnn_model"
PYTORCH_WEIGHTS = ROOT / "routine_notebooks" / "yolo11n-pose.pt"


def _default_weights() -> Path:
    """Prefer the Pi-optimized export and retain a fallback for desktop tests."""
    return NCNN_WEIGHTS if NCNN_WEIGHTS.is_dir() else PYTORCH_WEIGHTS


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--weights",
        type=Path,
        default=_default_weights(),
        help="YOLO pose .pt file or NCNN model directory (default: %(default)s)",
    )
    parser.add_argument("--width", type=int, default=640, help="Camera frame width")
    parser.add_argument("--height", type=int, default=480, help="Camera frame height")
    parser.add_argument("--fps", type=float, default=10.0, help="Requested camera frame rate")
    parser.add_argument("--imgsz", type=int, default=416, help="YOLO inference size")
    parser.add_argument("--conf", type=float, default=0.20, help="Minimum tracker detection confidence")
    parser.add_argument("--person-conf", type=float, default=0.45,
                        help="Confidence required to confirm a new person track")
    parser.add_argument("--debug", action="store_true", help="Print screening changes and periodic diagnostics")
    parser.add_argument(
        "--show",
        action="store_true",
        help="Show annotated frames on a Raspberry Pi desktop display",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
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

    def camera_frames() -> Iterator[np.ndarray]:
        while True:
            # Picamera2's RGB888 array is laid out B, G, R, as expected by OpenCV.
            yield camera.capture_array("main")

    def report_possible_fall(event: dict) -> None:
        elapsed = time.monotonic() - started
        print(
            f"\nPOSSIBLE FALL (camera session {elapsed:.1f}s) "
            f"(person track {event['track_id']}). Check the person immediately.",
            flush=True,
        )

    started = time.monotonic()
    camera.start()
    print(f"Live screening version: {LIVE_SCREEN_VERSION}", flush=True)
    print(f"Camera screening started: {args.width}x{args.height} at ~{args.fps:g} FPS")
    print(f"Pose weights: {weights}")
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
        )
    except KeyboardInterrupt:
        print("\nCamera screening stopped.")
    finally:
        camera.stop()


if __name__ == "__main__":
    main()
