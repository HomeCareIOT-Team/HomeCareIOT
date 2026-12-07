"""Validation-select a blend of V4 pose, V12 temporal, and V14 hierarchy."""

from pathlib import Path
import json

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "routine_notebooks"
FEATURE_DIR = ROOT / "processed_skeletons"
V4_DIR = NB / "outputs" / "activity_v4"
V12_DIR = NB / "outputs" / "activity_v12_weighted_temporal"
V14_DIR = NB / "outputs" / "activity_v14_hierarchical"
OBJECT_DIR = NB / "outputs" / "activity_v8_temporal_interaction"

X = np.load(FEATURE_DIR / "X_60_axis_blocks.npy", mmap_mode="r")
y = np.load(FEATURE_DIR / "y.npy")
labels = np.load(FEATURE_DIR / "labels.npy", allow_pickle=True).astype(str)
metadata = pd.read_csv(ROOT / "toyota_clean_metadata.csv")
object_features = np.load(OBJECT_DIR / "temporal_object_interaction_features.npy", mmap_mode="r")
object_names = np.load(OBJECT_DIR / "temporal_object_video_names.npy", allow_pickle=True).astype(str)
if not np.array_equal(object_names, metadata["video_name"].astype(str).to_numpy()):
    raise ValueError("Temporal object features do not align with metadata.")

train_subjects = {"03", "04", "06", "07", "09", "12", "13", "15", "17", "19", "25"}
validation_subjects = {"06", "15", "19"}
subjects = metadata["video_name"].str.extract(r"_p(\d+)_r\d+_v\d+_c\d+", expand=False).str.zfill(2)
usable = metadata["usable_frames"].ge(10).to_numpy()
val_mask = usable & subjects.isin(validation_subjects).to_numpy()
test_mask = usable & ~subjects.isin(train_subjects).to_numpy()

def pose_motion(values):
    values = np.asarray(values, dtype=np.float32)
    return np.concatenate([values, np.diff(values, axis=1, prepend=values[:, :1])], axis=-1)

X_val = pose_motion(X[val_mask])
X_test = pose_motion(X[test_mask])
O_val = np.asarray(object_features[val_mask], dtype=np.float32)
O_test = np.asarray(object_features[test_mask], dtype=np.float32)
y_val, y_test = y[val_mask], y[test_mask]

v4 = tf.keras.models.load_model(V4_DIR / "best_activity_model_v4.keras", compile=False)
v12 = tf.keras.models.load_model(V12_DIR / "best_activity_model_v12_weighted_temporal.keras", compile=False)
v14 = tf.keras.models.load_model(V14_DIR / "best_activity_model_v14_hierarchical.keras", compile=False)

v4_val = v4.predict(X_val, batch_size=64, verbose=0)
v4_test = v4.predict(X_test, batch_size=64, verbose=0)
v12_val = v12.predict([X_val, O_val], batch_size=64, verbose=0)
v12_test = v12.predict([X_test, O_test], batch_size=64, verbose=0)
v14_val_outputs = v14.predict([X_val, O_val], batch_size=64, verbose=0)
v14_test_outputs = v14.predict([X_test, O_test], batch_size=64, verbose=0)
v14_val = v14_val_outputs["activity"]
v14_test = v14_test_outputs["activity"]

rows = []
for w12_i in range(21):
    for w14_i in range(21 - w12_i):
        w12 = w12_i / 20.0
        w14 = w14_i / 20.0
        w4 = 1.0 - w12 - w14
        probabilities = w4 * v4_val + w12 * v12_val + w14 * v14_val
        predictions = probabilities.argmax(axis=1)
        rows.append({
            "v4_pose_weight": w4,
            "v12_temporal_weight": w12,
            "v14_hierarchical_weight": w14,
            "accuracy": accuracy_score(y_val, predictions),
            "macro_f1": f1_score(y_val, predictions, labels=np.arange(len(labels)), average="macro", zero_division=0),
        })
search = pd.DataFrame(rows)
search.to_csv(V14_DIR / "validation_blend_search.csv", index=False)
selected = search.sort_values(
    ["accuracy", "macro_f1", "v14_hierarchical_weight"], ascending=[False, False, False]
).iloc[0]
w4 = float(selected["v4_pose_weight"])
w12 = float(selected["v12_temporal_weight"])
w14 = float(selected["v14_hierarchical_weight"])
raw_val = w4 * v4_val + w12 * v12_val + w14 * v14_val
raw_test = w4 * v4_test + w12 * v12_test + w14 * v14_test

# Record family/prior calibration candidates for analysis, but retain the
# uncalibrated family output by default. In this experiment, prior correction
# favored frequent labels at the expense of rare classes on held-out subjects.
class_counts = pd.read_csv(V14_DIR / "class_counts.csv")["train_videos"].to_numpy(dtype=np.float64)
fine_weights = np.sqrt(class_counts.max() / class_counts)
families = [
    "Cook", "Cook", "Cook", "Cook", "Cook", "Cook",
    "Drink", "Drink", "Drink", "Drink", "Eat", "Eat",
    "Mobility", "Posture", "Posture", "Mobility",
    "PrepareHotDrink", "PrepareHotDrink", "PrepareHotDrink", "PrepareHotDrink",
    "Pour", "Pour", "Pour", "HandheldEntertainment", "Posture", "Medication",
    "HandheldEntertainment", "HandheldEntertainment", "HandheldEntertainment", "Mobility",
    "HandheldEntertainment",
]
family_names = sorted(set(families))
family_ids = np.array([family_names.index(name) for name in families])
calibration_rows = []
eps = 1e-8
for family_strength in (0.0, 0.25, 0.5, 0.75, 1.0):
    for class_prior_strength in np.linspace(0.0, 1.0, 11):
        val_scores = np.log(np.maximum(raw_val, eps))
        test_scores = np.log(np.maximum(raw_test, eps))
        if family_strength:
            val_scores += family_strength * np.log(np.maximum(v14_val_outputs["family"][:, family_ids], eps))
            test_scores += family_strength * np.log(np.maximum(v14_test_outputs["family"][:, family_ids], eps))
        if class_prior_strength:
            correction = class_prior_strength * np.log(fine_weights)
            val_scores -= correction
            test_scores -= correction
        val_pred = val_scores.argmax(axis=1)
        calibration_rows.append({
            "family_strength": float(family_strength),
            "class_prior_strength": float(class_prior_strength),
            "accuracy": accuracy_score(y_val, val_pred),
            "macro_f1": f1_score(y_val, val_pred, labels=np.arange(len(labels)), average="macro", zero_division=0),
        })
calibration = pd.DataFrame(calibration_rows)
calibration.to_csv(V14_DIR / "validation_calibration_search.csv", index=False)
# Keep the uncalibrated hierarchical output for final predictions. Calibration
# rows remain available for audit, but they aren't automatically applied.
cal = calibration.loc[
    calibration["family_strength"].eq(0.0) & calibration["class_prior_strength"].eq(0.0)
].iloc[0]
family_strength = 0.0
class_prior_strength = 0.0
val_scores = np.log(np.maximum(raw_val, eps))
test_scores = np.log(np.maximum(raw_test, eps))
if family_strength:
    val_scores += family_strength * np.log(np.maximum(v14_val_outputs["family"][:, family_ids], eps))
    test_scores += family_strength * np.log(np.maximum(v14_test_outputs["family"][:, family_ids], eps))
if class_prior_strength:
    correction = class_prior_strength * np.log(fine_weights)
    val_scores -= correction
    test_scores -= correction
predictions = test_scores.argmax(axis=1)
calibrated_probabilities = np.exp(test_scores - test_scores.max(axis=1, keepdims=True))
calibrated_probabilities /= calibrated_probabilities.sum(axis=1, keepdims=True)
accuracy = float(accuracy_score(y_test, predictions))
macro_f1 = float(f1_score(y_test, predictions, labels=np.arange(len(labels)), average="macro", zero_division=0))
family_test_accuracy = float(accuracy_score(family_ids[y_test], v14_test_outputs["family"].argmax(axis=1)))

report = classification_report(y_test, predictions, labels=np.arange(len(labels)), target_names=labels.tolist(), output_dict=True, zero_division=0)
balanced_accuracy = float(np.mean([report[label]["recall"] for label in labels]))
pd.DataFrame(report).transpose().to_csv(V14_DIR / "ensemble_test_report.csv")
pd.DataFrame(confusion_matrix(y_test, predictions, labels=np.arange(len(labels))), index=labels, columns=labels).to_csv(V14_DIR / "ensemble_confusion_matrix.csv")
pred_frame = metadata.loc[test_mask, ["video_name", "activity"]].copy()
pred_frame["subject"] = subjects[test_mask].to_numpy()
pred_frame["predicted_activity"] = labels[predictions]
pred_frame["confidence"] = calibrated_probabilities.max(axis=1)
pred_frame.to_csv(V14_DIR / "ensemble_test_predictions.csv", index=False)

summary = {
    "weights": {"v4_pose": w4, "v12_yolo11n_temporal": w12, "v14_hierarchical": w14},
    "family_strength": family_strength,
    "class_prior_strength": class_prior_strength,
    "validation_baseline_macro_f1": float(cal["macro_f1"]),
    "validation_accuracy": float(cal["accuracy"]),
    "validation_macro_f1": float(cal["macro_f1"]),
    "test_accuracy": accuracy,
    "test_macro_f1": macro_f1,
    "test_balanced_accuracy": balanced_accuracy,
    "v14_family_head_test_accuracy": family_test_accuracy,
    "test_videos": int(len(y_test)),
    "validation_subjects": sorted(validation_subjects),
    "test_subjects": sorted(subjects[test_mask].unique()),
}
(V14_DIR / "ensemble_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(f"Validation-selected weights: V4={w4:.2f}, V12={w12:.2f}, V14={w14:.2f}")
print(f"Calibration strengths: family={family_strength:.2f}, class-prior={class_prior_strength:.2f}")
print(f"Validation accuracy: {summary['validation_accuracy'] * 100:.2f}%")
print(f"Validation macro-F1: {summary['validation_macro_f1']:.4f}")
print(f"Test accuracy: {accuracy * 100:.2f}%")
print(f"Test macro-F1: {macro_f1:.4f}")
print(f"Test balanced accuracy (mean class recall): {balanced_accuracy * 100:.2f}%")
print(f"V14 coarse-family test accuracy: {family_test_accuracy * 100:.2f}%")
print("Saved validation search and test reports to:", V14_DIR)
