"""Replay a saved video through the live pose rule using video timestamps."""

import argparse
from pathlib import Path

from live_fall import detect_live_frames


def main():
    import cv2

    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--weights", type=Path, default=root / "routine_notebooks" / "yolo11n-pose_ncnn_model")
    parser.add_argument("--sample-fps", type=float, default=3, help="Frames per video second to analyze")
    parser.add_argument("--imgsz", type=int, default=416)
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--temporal-model", type=Path, help="Experimental temporal forest NPZ")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--trace", action="store_true", help="Print each sampled pose and decision")
    args = parser.parse_args()
    if args.sample_fps <= 0:
        parser.error("--sample-fps must be positive")
    forest = None
    if args.temporal_model:
        from temporal_forest import TemporalForest
        forest = TemporalForest(args.temporal_model)
    cap = cv2.VideoCapture(str(args.video))
    if not cap.isOpened():
        raise SystemExit(f"Could not open video: {args.video}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not 0 < fps < 1000:
        cap.release()
        raise SystemExit("Video has no usable frame rate.")
    timestamp = [0.0]
    count = [0]
    events = []

    def frames():
        index = 0
        next_time = 0.0
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                t = index / fps
                index += 1
                if t + 1e-6 < next_time:
                    continue
                timestamp[0] = t
                count[0] += 1
                next_time = t + 1 / args.sample_fps
                yield frame
        finally:
            cap.release()

    def alert(event):
        events.append(event)
        print(f"POSSIBLE FALL at {event['seconds']:.2f}s (track {event['track_id']})", flush=True)

    try:
        detect_live_frames(frames(), weights=args.weights, imgsz=args.imgsz, show=args.show,
                           debug=args.debug or args.trace, debug_interval=0.01 if args.trace else 2.0,
                           on_event=alert, clock=lambda: timestamp[0], forest=forest)
    finally:
        cap.release()
    print(f"Analyzed {count[0]} frames. Possible fall alerts: {len(events)}")
    print("Review the video to determine whether any alerts or misses were correct.")


if __name__ == "__main__":
    main()
