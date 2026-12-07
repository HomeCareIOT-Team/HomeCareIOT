"""Select a V4/V12 probability blend on validation and report test metrics."""

from pathlib import Path
import json

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import accuracy_score, classification_report, f1_score


ROOT = Path(__file__).resolve().parents[1]
FEATURE_DIR = ROOT / "processed_skeletons"
NOTEBOOK_DIR = ROOT / "routine_notebooks"
V4_DIR = NOTEBOOK_DIR / "outputs" / "activity_v4"
V12_DIR = NOTEBOOK_DIR / "outputs" / "activity_v12_weighted_temporal"
OBJECT_DIR = NOTEBOOK_DIR / "outputs" / "activity_v8_temporal_interaction"

X = np.load(FEATURE_DIR / "X_60_axis_blocks.npy", mmap_mode="r")
y = np.load(FEATURE_DIR / "y.npy")
labels = np.load(FEATURE_DIR / "labels.npy", allow_pickle=True).astype(str)
metadata = pd.read_csv(ROOT / "toyota_clean_metadata.csv")
object_features = np.load(
    OBJECT_DIR / "temporal_object_interaction_features.npy", mmap_mode="r"
)
object_names = np.load(
    OBJECT_DIR / "temporal_object_video_names.npy", allow_pickle=True
).astype(str)
if not np.array_equal(object_names, metadata["video_name"].astype(str).to_numpy()):
    raise ValueError("Object feature rows do not align with metadata.")

train_subjects = {"03", "04", "06", "07", "09", "12", "13", "15", "17", "19", "25"}
validation_subjects = {"06", "15", "19"}
subjects = metadata["video_name"].str.extract(
    r"_p(\d+)_r\d+_v\d+_c\d+", expand=False
).str.zfill(2)
usable = metadata["usable_frames"].ge(10).to_numpy()
validation_mask = usable & subjects.isin(validation_subjects).to_numpy()
test_mask = usable & ~subjects.isin(train_subjects).to_numpy()

def pose_and_motion(values):
    values = np.asarray(values, dtype=np.float32)
    return np.concatenate(
        [values, np.diff(values, axis=1, prepend=values[:, :1])], axis=-1
    )


X_validation = pose_and_motion(X[validation_mask])
X_test = pose_and_motion(X[test_mask])
objects_validation = np.asarray(object_features[validation_mask], dtype=np.float32)
objects_test = np.asarray(object_features[test_mask], dtype=np.float32)
y_validation, y_test = y[validation_mask], y[test_mask]

pose_model = tf.keras.models.load_model(V4_DIR / "best_activity_model_v4.keras")
temporal_model = tf.keras.models.load_model(
    V12_DIR / "best_activity_model_v12_weighted_temporal.keras"
)
pose_validation_probabilities = pose_model.predict(
    X_validation, batch_size=64, verbose=0
)
temporal_validation_probabilities = temporal_model.predict(
    [X_validation, objects_validation], batch_size=64, verbose=0
)

search_rows = []
for temporal_weight in np.linspace(0.0, 1.0, 21):
    probabilities = (
        (1.0 - temporal_weight) * pose_validation_probabilities
        + temporal_weight * temporal_validation_probabilities
    )
    predictions = probabilities.argmax(axis=1)
    search_rows.append({
        "temporal_model_weight": float(temporal_weight),
        "accuracy": float(accuracy_score(y_validation, predictions)),
        "macro_f1": float(f1_score(
            y_validation, predictions, labels=np.arange(len(labels)),
            average="macro", zero_division=0,
        )),
    })

search = pd.DataFrame(search_rows)
search.to_csv(V12_DIR / "validation_blend_search.csv", index=False)
# The blend is chosen using validation accuracy only (macro F1 breaks ties).
selected = search.sort_values(
    ["accuracy", "macro_f1", "temporal_model_weight"],
    ascending=[False, False, False],
).iloc[0]
temporal_weight = float(selected["temporal_model_weight"])

pose_test_probabilities = pose_model.predict(X_test, batch_size=64, verbose=0)
temporal_test_probabilities = temporal_model.predict(
    [X_test, objects_test], batch_size=64, verbose=0
)
test_probabilities = (
    (1.0 - temporal_weight) * pose_test_probabilities
    + temporal_weight * temporal_test_probabilities
)
test_predictions = test_probabilities.argmax(axis=1)
test_accuracy = float(accuracy_score(y_test, test_predictions))
test_macro_f1 = float(f1_score(
    y_test, test_predictions, labels=np.arange(len(labels)),
    average="macro", zero_division=0,
))

test_report = classification_report(
    y_test, test_predictions, labels=np.arange(len(labels)),
    target_names=labels.tolist(), output_dict=True, zero_division=0,
)
pd.DataFrame(test_report).transpose().to_csv(V12_DIR / "ensemble_test_report.csv")
predictions_frame = metadata.loc[test_mask, ["video_name", "activity"]].copy()
predictions_frame["subject"] = subjects[test_mask].to_numpy()
predictions_frame["predicted_activity"] = labels[test_predictions]
predictions_frame["confidence"] = test_probabilities.max(axis=1)
predictions_frame.to_csv(V12_DIR / "ensemble_test_predictions.csv", index=False)

summary = {
    "selected_temporal_model_weight": temporal_weight,
    "validation_accuracy": float(selected["accuracy"]),
    "validation_macro_f1": float(selected["macro_f1"]),
    "test_accuracy": test_accuracy,
    "test_macro_f1": test_macro_f1,
    "test_videos": int(len(y_test)),
    "train_subjects": sorted(train_subjects - validation_subjects),
    "validation_subjects": sorted(validation_subjects),
    "test_subjects": sorted(subjects[test_mask].unique()),
}
(V12_DIR / "ensemble_summary.json").write_text(
    json.dumps(summary, indent=2), encoding="utf-8"
)

print("Validation search (temporal-model blend weight):")
print(search.to_string(index=False, float_format=lambda value: f"{value:.4f}"))
print(f"Selected blend weight from validation: {temporal_weight:.2f}")
print(f"Selected validation accuracy: {selected['accuracy'] * 100:.2f}%")
print(f"Selected validation macro-F1: {selected['macro_f1']:.4f}")
print(f"Ensemble test accuracy: {test_accuracy * 100:.2f}%")
print(f"Ensemble test macro-F1: {test_macro_f1:.4f}")
print("Saved ensemble metrics and predictions to:", V12_DIR)
