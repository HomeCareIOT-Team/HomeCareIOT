"""Replay a saved clip frame-by-frame through the live fall detector.

This validates the frame-stream interface before a Raspberry Pi camera is
attached. It does not model camera latency or real-world accuracy.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from fall_detection import detect_video


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="Saved video to replay as a frame stream")
    parser.add_argument(
        "--weights", type=Path,
        default=root / "routine_notebooks" / "yolo11n-pose.pt",
    )
    parser.add_argument(
        "--classifier", type=Path,
        default=root / "fall_detection_output" / "fall_random_forest.joblib",
    )
    parser.add_argument("--output", type=Path, default=None, help="Optional annotated MP4 output")
    parser.add_argument("--conf", type=float, default=0.10)
    parser.add_argument("--imgsz", type=int, default=960)
    parser.add_argument("--show", action="store_true", help="Show the annotated frames in a window")
    args = parser.parse_args()

    video = args.video if args.video.is_absolute() else (root / args.video)
    weights = args.weights if args.weights.is_absolute() else (root / args.weights)
    classifier = args.classifier if args.classifier.is_absolute() else (root / args.classifier)
    output = args.output if args.output is None or args.output.is_absolute() else (root / args.output)

    if not video.is_file():
        raise FileNotFoundError(f"Video not found: {video}")
    if not weights.is_file():
        raise FileNotFoundError(f"Pose weights not found: {weights}")
    if not classifier.is_file():
        raise FileNotFoundError(f"Fall classifier not found: {classifier}")

    started = time.perf_counter()

    def report_event(event: dict) -> None:
        print(
            f"POSSIBLE FALL at {event['seconds']:.2f}s "
            f"(track {event['track_id']})",
            flush=True,
        )

    events = detect_video(
        video,
        weights=weights,
        classifier=classifier,
        output=output,
        conf=args.conf,
        imgsz=args.imgsz,
        show=args.show,
        on_event=report_event,
    )
    elapsed = time.perf_counter() - started
    summary = next(
        (event for event in events if event.get("source") == "trained_clip_classifier"),
        None,
    )
    print(f"\nFinished replay: {video.name}")
    if summary is None:
        print("FINAL PREDICTION: NO PREDICTION (no usable person pose was detected)")
    else:
        print(f"FINAL PREDICTION: {summary['prediction']}")
        print(f"Random Forest score: {summary['fall_probability']:.1%}")
        print(f"Temporal fall candidate: {summary['temporal_fall_candidate']}")
        print(summary["decision_reason"])
    print(f"Processing time: {elapsed:.1f}s")
    if output is not None:
        print(f"Annotated output: {output}")


if __name__ == "__main__":
    main()
