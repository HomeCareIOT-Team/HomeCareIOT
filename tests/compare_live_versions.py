"""Compare current and archived v2 rules on the same sampled pose tracks.

Run from the project root with Python 3.10+ and the pose dependencies installed.
Folder names are provisional labels. This is a development check.
"""

import argparse
import sys
import types
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import live_fall


def main():
    import cv2

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=6, help="Number of clips per folder")
    parser.add_argument("--start", type=int, default=0, help="Skip this many sorted clips per folder")
    parser.add_argument("--sample-fps", type=float, default=3)
    parser.add_argument("--imgsz", type=int, default=320)
    args = parser.parse_args()
    if args.count < 1 or args.start < 0 or args.sample_fps <= 0:
        parser.error("count and sample-fps must be positive")

    old = types.ModuleType("live_fall_v2_reference")
    sys.modules[old.__name__] = old
    with zipfile.ZipFile(ROOT / "homecare_pi_live_update_v2.zip") as archive:
        exec(compile(archive.read("live_fall.py"), old.__name__, "exec"), old.__dict__)
    base = live_fall.LiveFallMonitor

    for folder in ("FALL MERGED", "ADL MERGED"):
        totals = [0, 0, 0]
        videos = sorted((ROOT / "fall detection data1" / folder).glob("*.mp4"))
        for video in videos[args.start:args.start + args.count]:
            old_alerts = []
            new_alerts = []

            class CompareMonitor(base):
                def __init__(self, person_conf):
                    super().__init__(person_conf)
                    self.old = old.LiveFallMonitor(person_conf)

                def update(self, track_id, sample, confidence):
                    if self.old.update(track_id, sample, confidence)[1]:
                        old_alerts.append(sample.t)
                    return super().update(track_id, sample, confidence)

            cap = cv2.VideoCapture(str(video))
            fps = cap.get(cv2.CAP_PROP_FPS)
            if not cap.isOpened() or not 0 < fps < 1000:
                cap.release()
                raise RuntimeError(f"Cannot read video or FPS: {video}")
            timestamp = [0.0]

            def frames():
                index, next_time = 0, 0.0
                while True:
                    ok, frame = cap.read()
                    if not ok:
                        return
                    t = index / fps
                    index += 1
                    if t + 1e-6 < next_time:
                        continue
                    timestamp[0] = t
                    next_time = t + 1 / args.sample_fps
                    yield frame

            try:
                with patch.object(live_fall, "LiveFallMonitor", CompareMonitor):
                    live_fall.detect_live_frames(
                        frames(), weights=ROOT / "routine_notebooks/yolo11n-pose_ncnn_model",
                        imgsz=args.imgsz, clock=lambda: timestamp[0],
                        on_event=lambda event: new_alerts.append(event["seconds"]),
                    )
            finally:
                cap.release()
            totals[0] += 1
            totals[1] += bool(old_alerts)
            totals[2] += bool(new_alerts)
            print(f"{folder}/{video.name} v2={bool(old_alerts)} current={bool(new_alerts)}", flush=True)
        print(f"{folder}: {totals[0]} clips, v2 alerted {totals[1]}, current alerted {totals[2]}", flush=True)


if __name__ == "__main__":
    main()
