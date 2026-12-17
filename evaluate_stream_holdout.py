"""Evaluate the frame-by-frame detector on saved Dataset 1 holdout videos."""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path

import numpy as np

from fall_detection import detect_video


def main() -> None:
    root = Path(__file__).resolve().parent
    output_dir = root / "fall_detection_output"
    data = np.load(output_dir / "fall_training_data.npz", allow_pickle=False)
    test_indices = data["test_indices"].astype(int)
    weights = root / "routine_notebooks" / "yolo11n-pose.pt"
    classifier = output_dir / "fall_random_forest_holdout.joblib"
    rows: list[dict[str, object]] = []

    if not len(test_indices):
        raise ValueError("The saved training data has no holdout rows.")
    if not weights.is_file() or not classifier.is_file():
        raise FileNotFoundError("Pose weights or holdout classifier are missing.")

    for count, row_index in enumerate(test_indices, start=1):
        relative = str(data["video_names"][row_index])
        video = root / relative
        actual = "FALL" if int(data["labels"][row_index]) == 1 else "NO FALL"
        started = time.perf_counter()
        events = detect_video(
            video,
            weights=weights,
            classifier=classifier,
            conf=0.10,
            imgsz=960,
        )
        elapsed = time.perf_counter() - started
        result = next(
            (event for event in events if event.get("source") == "trained_clip_classifier"),
            None,
        )
        predicted = result["prediction"] if result else "NO PREDICTION"
        row = {
            "video": relative,
            "actual": actual,
            "prediction": predicted,
            "correct": predicted == actual,
            "fall_score": result["fall_probability"] if result else "",
            "classifier_vote": result["classifier_vote"] if result else "",
            "temporal_candidate": result["temporal_fall_candidate"] if result else False,
            "seconds": round(elapsed, 3),
        }
        rows.append(row)
        print(
            f"[{count}/{len(test_indices)}] {Path(relative).name}: "
            f"pred={predicted}, actual={actual}, correct={row['correct']}, "
            f"temporal={row['temporal_candidate']}, {elapsed:.1f}s",
            flush=True,
        )

    labels = [str(row["actual"]) for row in rows]
    predictions = [str(row["prediction"]) for row in rows]
    correct = sum(row["correct"] is True for row in rows)
    actual_fall = [a == "FALL" for a in labels]
    predicted_fall = [p == "FALL" for p in predictions]
    tp = sum(a and p for a, p in zip(actual_fall, predicted_fall))
    tn = sum((not a) and (not p) for a, p in zip(actual_fall, predicted_fall))
    fp = sum((not a) and p for a, p in zip(actual_fall, predicted_fall))
    fn = sum(a and (not p) for a, p in zip(actual_fall, predicted_fall))
    metrics = {
        "evaluation": "Sequential video replay with runtime classifier + temporal candidate decision",
        "videos": len(rows),
        "accuracy": correct / len(rows),
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "no_prediction": sum(p == "NO PREDICTION" for p in predictions),
        "mean_inference_seconds_per_clip": float(np.mean([row["seconds"] for row in rows])),
        "note": "Video-file replay does not measure Raspberry Pi camera latency or real-world generalization.",
    }
    csv_path = output_dir / "holdout_stream_evaluation.csv"
    json_path = output_dir / "holdout_stream_evaluation.json"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    json_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("\nEnd-to-end holdout metrics:")
    print(json.dumps(metrics, indent=2))
    print("Saved detailed results:", csv_path)


if __name__ == "__main__":
    main()
