"""Evaluate rolling alerts on the saved video-level holdout using its holdout forest."""

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np

from live_fall import detect_live_frames
from window_fall import RollingForest


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-fps", type=float, default=2.7)
    parser.add_argument("--imgsz", type=int, default=320)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--classifier", type=Path, help="Holdout-only forest; defaults to the exported holdout model")
    parser.add_argument("--limit", type=int, default=0, help="Optional smoke-test clip limit")
    args = parser.parse_args()
    if args.sample_fps <= 0 or args.limit < 0:
        parser.error("Invalid sampling rate or limit")
    out = root / "fall_detection_output"
    classifier = args.classifier or out / "fall_random_forest_holdout_live.npz"
    data = np.load(out / "fall_training_data.npz", allow_pickle=False)
    indices = data["test_indices"].astype(int)
    if args.limit:
        indices = indices[:args.limit]
    weights = root / "routine_notebooks/yolo11n-pose_ncnn_model"
    rows = []
    for index in indices:
        name = str(data["video_names"][index])
        cap = cv2.VideoCapture(str(root / name))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not 0 < fps < 1000:
            cap.release()
            raise RuntimeError(f"Cannot read {name}")
        duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps
        forest = RollingForest.load(classifier, threshold=args.threshold)
        stamp = [0.0]
        alerts = []

        def frames():
            i, next_time = 0, 0.0
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                t = i / fps
                i += 1
                if t + 1e-6 < next_time:
                    continue
                stamp[0] = t
                next_time = t + 1 / args.sample_fps
                yield frame

        try:
            detect_live_frames(frames(), weights=weights, imgsz=args.imgsz, forest=forest,
                               clock=lambda: stamp[0], on_event=lambda e: alerts.append(e["seconds"]))
        finally:
            cap.release()
        row = {"video": name, "actual_fall": int(data["labels"][index]), "alert": int(bool(alerts)),
               "alerts": len(alerts), "first_alert_seconds": alerts[0] if alerts else "",
               "scored_windows": forest.scored_windows, "max_score": forest.max_score,
               "duration_seconds": duration}
        rows.append(row)
        print(f"[{len(rows)}/{len(indices)}] {name} actual={row['actual_fall']} alert={row['alert']} "
              f"windows={forest.scored_windows}", flush=True)
    if not rows:
        raise RuntimeError("Empty holdout")
    tp = sum(r["actual_fall"] == 1 and r["alert"] == 1 for r in rows)
    tn = sum(r["actual_fall"] == 0 and r["alert"] == 0 for r in rows)
    fp = sum(r["actual_fall"] == 0 and r["alert"] == 1 for r in rows)
    fn = sum(r["actual_fall"] == 1 and r["alert"] == 0 for r in rows)
    metrics = {"clips": len(rows), "tp": tp, "tn": tn, "fp": fp, "fn": fn,
               "fall_recall": tp / max(tp + fn, 1), "fall_precision": tp / max(tp + fp, 1),
               "accuracy": (tp + tn) / len(rows),
               "no_scored_windows": sum(r["scored_windows"] == 0 for r in rows),
               "nonfall_false_alerts_per_hour": sum(r["alerts"] for r in rows if r["actual_fall"] == 0)
                   / max(sum(r["duration_seconds"] for r in rows if r["actual_fall"] == 0) / 3600, 1e-9),
               "sample_fps": args.sample_fps, "imgsz": args.imgsz, "threshold": args.threshold,
               "scope": "Video-level any-alert holdout replay; no-score clips count as no alert. Not Pi validation."}
    suffix = "_smoke" if args.limit else ""
    with (out / f"rolling_forest_holdout{suffix}.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    (out / f"rolling_forest_holdout{suffix}.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
