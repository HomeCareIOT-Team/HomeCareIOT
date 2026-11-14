"""Compare V8 and V9, including probability ensembles, on the fixed held-out set."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score
from tensorflow import keras


PROJECT_DIR = Path(__file__).resolve().parents[1]
FEATURE_DIR = PROJECT_DIR / "processed_skeletons"
NOTEBOOK_DIR = PROJECT_DIR / "routine_notebooks"
V8_DIR = NOTEBOOK_DIR / "outputs" / "activity_v8_temporal_interaction"
V9_DIR = NOTEBOOK_DIR / "outputs" / "activity_v9_normalized"
V10_DIR = NOTEBOOK_DIR / "outputs" / "activity_v10_pose_relations"
VALIDATION_SUBJECTS = {"07", "09", "12"}

metadata = pd.read_csv(PROJECT_DIR / "toyota_clean_metadata.csv")
subjects = metadata["video_name"].str.extract(
    r"_p(\d+)_r\d+_v\d+_c\d+", expand=False
).str.zfill(2)
usable = metadata["usable_frames"].ge(10).to_numpy()
validation_mask = usable & subjects.isin(VALIDATION_SUBJECTS).to_numpy()
y = np.load(FEATURE_DIR / "y.npy")[validation_mask]
labels = np.load(FEATURE_DIR / "labels.npy", allow_pickle=True).astype(str)
X_original = np.load(FEATURE_DIR / "X_60.npy", mmap_mode="r")
X_positions = np.asarray(X_original[validation_mask], dtype=np.float32).reshape(
    -1, 60, 3, 13
).transpose(0, 1, 3, 2).copy()
motion = np.diff(X_positions, axis=1, prepend=X_positions[:, :1])
X_pose = np.concatenate([X_positions, motion], axis=-1)
velocity = motion
acceleration = np.diff(velocity, axis=1, prepend=velocity[:, :1])
body_center = X_positions.mean(axis=2, keepdims=True)
relative_pose = X_positions - body_center
relative_velocity = np.diff(relative_pose, axis=1, prepend=relative_pose[:, :1])
X_pose_relations = np.concatenate(
    [X_positions, relative_pose, velocity, relative_velocity, acceleration], axis=-1
).astype(np.float32, copy=False)
X_objects = np.asarray(np.load(
    V8_DIR / "temporal_object_interaction_features.npy", mmap_mode="r"
)[validation_mask], dtype=np.float32)

probabilities = {}
for version, model_path, model_dir in (
    ("V8", V8_DIR / "best_activity_model_v8.keras", V8_DIR),
    ("V9", V9_DIR / "best_activity_model_v9_normalized.keras", V9_DIR),
    ("V10", V10_DIR / "best_activity_model_v10_pose_relations.keras", V10_DIR),
):
    model = keras.models.load_model(model_path)
    pose_input = X_pose_relations if version == "V10" else X_pose
    probabilities[version] = model.predict(
        [pose_input, X_objects], batch_size=64, verbose=0
    )
    np.save(model_dir / "validation_probabilities.npy", probabilities[version])

candidate_probabilities = {
    "V8": probabilities["V8"],
    "V9": probabilities["V9"],
    "V10": probabilities["V10"],
    "V8+V9": (probabilities["V8"] + probabilities["V9"]) / 2.0,
    "V8+V10": (probabilities["V8"] + probabilities["V10"]) / 2.0,
    "V9+V10": (probabilities["V9"] + probabilities["V10"]) / 2.0,
    "V8+V9+V10": (probabilities["V8"] + probabilities["V9"] + probabilities["V10"]) / 3.0,
}
rows = []
for candidate_name, p in candidate_probabilities.items():
    predicted = p.argmax(axis=1)
    rows.append({
        "candidate": candidate_name,
        "accuracy": accuracy_score(y, predicted),
        "macro_f1": f1_score(
            y, predicted, labels=np.arange(len(labels)), average="macro", zero_division=0
        ),
        "weighted_f1": f1_score(y, predicted, average="weighted", zero_division=0),
    })

result = pd.DataFrame(rows)
result.to_csv(V9_DIR / "ensemble_comparison.csv", index=False)
print(result.to_string(index=False))

best_candidate = result.sort_values(
    ["accuracy", "macro_f1"], ascending=False
).iloc[0]["candidate"]
ensemble_probabilities = candidate_probabilities[best_candidate]
ensemble_predictions = ensemble_probabilities.argmax(axis=1)
report = classification_report(
    y,
    ensemble_predictions,
    labels=np.arange(len(labels)),
    target_names=labels.tolist(),
    output_dict=True,
    zero_division=0,
)
pd.DataFrame(report).transpose().to_csv(
    V9_DIR / "ensemble_validation_report.csv"
)
prediction_table = metadata.loc[
    validation_mask, ["video_name", "activity"]
].copy()
prediction_table["subject"] = subjects[validation_mask].to_numpy()
prediction_table["predicted_activity"] = labels[ensemble_predictions]
prediction_table["confidence"] = ensemble_probabilities.max(axis=1)
prediction_table.to_csv(V9_DIR / "ensemble_validation_predictions.csv", index=False)
confusions = prediction_table.loc[
    prediction_table["activity"] != prediction_table["predicted_activity"]
].groupby(["activity", "predicted_activity"]).size().sort_values(ascending=False)
confusions.rename("count").to_csv(V9_DIR / "ensemble_top_confusions.csv")
print("Selected candidate:", best_candidate)
