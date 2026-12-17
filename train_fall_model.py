"""Extract multi-person temporal pose features and train a binary fall screener.

Usage (from the repository root):
  python train_fall_model.py --weights routine_notebooks/yolo11n-pose.pt

The split is by video, not by frame. The model is a small logistic classifier
for a proof-of-concept data set; its held-out metrics are saved alongside it.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score
from ultralytics import YOLO


FEATURE_NAMES = [
    "max_box_aspect", "mean_box_aspect", "max_torso_angle",
    "mean_torso_angle", "max_hip_y", "mean_hip_y", "max_downward_step",
    "horizontal_fraction", "upright_to_horizontal", "mean_pose_confidence",
]


def _features_for_video(video: Path, model: YOLO, samples: int, imgsz: int, conf: float) -> np.ndarray:
    cap = cv2.VideoCapture(str(video))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = max(int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), 1)
    height = max(int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)), 1)
    if total <= 0:
        cap.release()
        return np.zeros(len(FEATURE_NAMES), np.float32)

    frame_indices = np.unique(np.linspace(0, total - 1, min(samples, total), dtype=int))
    tracks: dict[int, list[tuple[float, float, float, float]]] = {}
    for frame_index in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(frame_index))
        ok, frame = cap.read()
        if not ok:
            continue
        result = model.track(
            frame, persist=True, tracker="bytetrack.yaml", classes=[0],
            conf=conf, iou=0.55, imgsz=imgsz, verbose=False,
        )[0]
        boxes = result.boxes
        if boxes is None or not len(boxes) or result.keypoints is None:
            continue
        ids = boxes.id
        ids = ids.int().cpu().tolist() if ids is not None else list(range(len(boxes)))
        xyxy = boxes.xyxy.cpu().numpy()
        points = result.keypoints.xy.cpu().numpy()
        point_conf = result.keypoints.conf
        point_conf = point_conf.cpu().numpy() if point_conf is not None else np.ones(points.shape[:2])
        for person_id, box, kp, kc in zip(ids, xyxy, points, point_conf):
            x1, y1, x2, y2 = map(float, box)
            box_w, box_h = max(x2 - x1, 1.0), max(y2 - y1, 1.0)
            aspect = box_w / box_h
            required = (5, 6, 11, 12)
            valid = all(i < len(kp) and kc[i] >= 0.12 for i in required)
            if valid:
                shoulders = (kp[5, :2] + kp[6, :2]) / 2
                hips = (kp[11, :2] + kp[12, :2]) / 2
                dx, dy = float(hips[0] - shoulders[0]), float(hips[1] - shoulders[1])
                angle = float(np.degrees(np.arctan2(abs(dx), max(abs(dy), 1e-4))))
                hip_y = float(hips[1] / height)
                pose_conf = float(np.mean(kc[list(required)]))
            else:
                angle = np.nan
                hip_y = float((y1 + y2) / (2 * height))
                pose_conf = float(np.mean(kc)) if len(kc) else 0.0
            tracks.setdefault(int(person_id), []).append((aspect, angle, hip_y, pose_conf))
    cap.release()

    person_features = []
    for observations in tracks.values():
        arr = np.asarray(observations, dtype=float)
        aspect = arr[:, 0]
        angle = arr[:, 1]
        hip_y = arr[:, 2]
        pose_conf = arr[:, 3]
        finite_angle = np.isfinite(angle)
        horiz = (np.where(finite_angle, angle > 52, False) | (aspect > 1.08))
        upright = finite_angle & (angle < 38) & (aspect < 0.95)
        drops = np.diff(hip_y)
        transition = any(upright[i] and np.any(horiz[i + 1:min(i + 5, len(horiz))]) for i in range(len(horiz)))
        person_features.append(np.asarray([
            np.max(aspect), np.mean(aspect),
            np.max(angle[finite_angle]) if finite_angle.any() else 0.0,
            np.mean(angle[finite_angle]) if finite_angle.any() else 0.0,
            np.max(hip_y), np.mean(hip_y),
            max(float(np.max(drops)) if len(drops) else 0.0, 0.0),
            np.mean(horiz), float(transition), np.mean(pose_conf),
        ], dtype=np.float32))
    # Clip-level labels only: max pooling lets any person's fall-like motion
    # contribute, rather than silently selecting detection index zero.
    return np.max(person_features, axis=0) if person_features else np.zeros(len(FEATURE_NAMES), np.float32)


def _fit_logistic(x: np.ndarray, y: np.ndarray, steps: int = 2500) -> tuple[np.ndarray, float, np.ndarray, np.ndarray]:
    mean = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale < 1e-6] = 1.0
    z = np.clip((x - mean) / scale, -8, 8)
    w = np.zeros(z.shape[1], dtype=np.float64)
    b = 0.0
    rate = 0.06
    for _ in range(steps):
        logits = np.clip(z @ w + b, -30, 30)
        p = 1.0 / (1.0 + np.exp(-logits))
        w -= rate * ((z.T @ (p - y)) / len(y) + 0.01 * w)
        b -= rate * float(np.mean(p - y))
    return w.astype(np.float32), float(b), mean.astype(np.float32), scale.astype(np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--weights", type=Path, default=Path("routine_notebooks/yolo11n-pose.pt"))
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--imgsz", type=int, default=960)
    parser.add_argument("--conf", type=float, default=0.10)
    args = parser.parse_args()
    root = args.root.resolve()
    weights = args.weights if args.weights.is_absolute() else root / args.weights
    model = YOLO(str(weights))

    videos: list[tuple[Path, int]] = []
    for folder, label in (("ADL MERGED", 0), ("FALL MERGED", 1)):
        directory = root / "fall detection data1" / folder
        if not directory.is_dir():
            raise FileNotFoundError(directory)
        videos.extend((p, label) for p in sorted(directory.rglob("*")) if p.is_file() and p.suffix.lower() in {".mp4", ".avi", ".mov", ".mkv"})
    if len({label for _, label in videos}) != 2:
        raise ValueError("Both ADL and FALL videos are required.")

    x_rows, y_rows, names = [], [], []
    for i, (video, label) in enumerate(videos, start=1):
        print(f"[{i}/{len(videos)}] {label} {video.name}", flush=True)
        x_rows.append(_features_for_video(video, model, args.samples, args.imgsz, args.conf))
        y_rows.append(label)
        names.append(str(video.relative_to(root)))
    x = np.asarray(x_rows, dtype=np.float32)
    y = np.asarray(y_rows, dtype=np.int32)

    rng = np.random.default_rng(42)
    train_idx, test_idx = [], []
    for cls in (0, 1):
        ids = np.flatnonzero(y == cls)
        rng.shuffle(ids)
        n_test = max(1, int(round(len(ids) * 0.25)))
        test_idx.extend(ids[:n_test])
        train_idx.extend(ids[n_test:])
    train_idx, test_idx = np.asarray(train_idx), np.asarray(test_idx)
    # Use a small nonlinear model to handle posture combinations that a linear
    # logistic boundary confuses (for example, lying down in bed vs. a fall).
    forest_params = {
        "n_estimators": 300,
        "min_samples_leaf": 2,
        "max_features": "sqrt",
        "class_weight": "balanced",
        "random_state": 42,
        "n_jobs": -1,
    }
    forest_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=91)
    cv_scores = cross_val_score(
        RandomForestClassifier(**forest_params),
        x[train_idx], y[train_idx], cv=forest_cv, scoring="accuracy", n_jobs=1,
    )
    test_model = RandomForestClassifier(**forest_params).fit(x[train_idx], y[train_idx])
    test_prob = test_model.predict_proba(x[test_idx])[:, 1]
    test_pred = (test_prob >= 0.5).astype(np.int32)
    tp = int(np.sum((test_pred == 1) & (y[test_idx] == 1)))
    tn = int(np.sum((test_pred == 0) & (y[test_idx] == 0)))
    fp = int(np.sum((test_pred == 1) & (y[test_idx] == 0)))
    fn = int(np.sum((test_pred == 0) & (y[test_idx] == 1)))
    metrics = {
        "classifier": "RandomForestClassifier",
        "metric_scope": "Classifier-only holdout metrics; runtime temporal-candidate combination is not included.",
        "test_videos": int(len(test_idx)), "threshold": 0.5,
        "train_cv_accuracy_mean": float(cv_scores.mean()),
        "train_cv_accuracy_std": float(cv_scores.std()),
        "accuracy": (tp + tn) / max(len(test_idx), 1),
        "fall_precision": tp / max(tp + fp, 1),
        "fall_recall": tp / max(tp + fn, 1),
        "fall_f1": 2 * tp / max(2 * tp + fp + fn, 1),
        "confusion_matrix_tn_fp_fn_tp": [[tn, fp], [fn, tp]],
    }

    # Keep the original logistic artifact for compatibility, and save the
    # selected forest as the deployment model after reporting held-out metrics.
    w, b, mean, scale = _fit_logistic(x, y)
    final_model = RandomForestClassifier(**forest_params).fit(x, y)
    out = root / "fall_detection_output"
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "fall_logistic_model.npz", weights=w, bias=np.float32(b), mean=mean, scale=scale, feature_names=np.asarray(FEATURE_NAMES))
    joblib.dump(test_model, out / "fall_random_forest_holdout.joblib")
    joblib.dump(final_model, out / "fall_random_forest.joblib")
    np.savez(out / "fall_training_data.npz", features=x, labels=y, video_names=np.asarray(names), test_indices=test_idx)
    metrics["training_videos"] = int(len(train_idx))
    metrics["positive_clips"] = int(y.sum())
    metrics["negative_clips"] = int(len(y) - y.sum())
    (out / "fall_model_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("Held-out metrics:", json.dumps(metrics, indent=2), flush=True)
    print("Saved held-out evaluator:", out / "fall_random_forest_holdout.joblib", flush=True)
    print("Saved deployment model:", out / "fall_random_forest.joblib", flush=True)


if __name__ == "__main__":
    main()
