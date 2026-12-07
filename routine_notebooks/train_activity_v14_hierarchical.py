"""Train pose plus YOLO temporal features with an auxiliary activity-family head.

The auxiliary head teaches the shared representation broad semantic families
(cooking, drinking, mobility, etc.) while retaining the original 31-way output.
This is an experiment on the established V4 subject split; it does not change
the held-out test subjects.
"""

from pathlib import Path
import json

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from tensorflow import keras
from tensorflow.keras import layers


SEED = 42
TRAIN_SUBJECTS = {"03", "04", "06", "07", "09", "12", "13", "15", "17", "19", "25"}
VALIDATION_SUBJECTS = {"06", "15", "19"}
MIN_USABLE_FRAMES = 10
MAX_EPOCHS = 80
BATCH_SIZE = 32
AUXILIARY_FAMILY_LOSS_WEIGHT = 0.30

PROJECT_DIR = Path(__file__).resolve().parents[1]
FEATURE_DIR = PROJECT_DIR / "processed_skeletons"
NOTEBOOK_DIR = PROJECT_DIR / "routine_notebooks"
OBJECT_CACHE_DIR = NOTEBOOK_DIR / "outputs" / "activity_v8_temporal_interaction"
OUTPUT_DIR = NOTEBOOK_DIR / "outputs" / "activity_v14_hierarchical"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Stable, readable broad groups. Each fine activity appears in exactly one.
FAMILY_PREFIX = {
    "Cook.Cleandishes": "Cook", "Cook.Cleanup": "Cook",
    "Cook.Cut": "Cook", "Cook.Stir": "Cook", "Cook.Usestove": "Cook",
    "Cutbread": "Cook",
    "Drink.Frombottle": "Drink", "Drink.Fromcan": "Drink",
    "Drink.Fromcup": "Drink", "Drink.Fromglass": "Drink",
    "Eat.Attable": "Eat", "Eat.Snack": "Eat",
    "Enter": "Mobility", "Leave": "Mobility", "Walk": "Mobility",
    "Getup": "Posture", "Laydown": "Posture", "Sitdown": "Posture",
    "Makecoffee.Pourgrains": "PrepareHotDrink",
    "Makecoffee.Pourwater": "PrepareHotDrink",
    "Maketea.Boilwater": "PrepareHotDrink",
    "Maketea.Insertteabag": "PrepareHotDrink",
    "Pour.Frombottle": "Pour", "Pour.Fromcan": "Pour",
    "Pour.Fromkettle": "Pour",
    "Readbook": "HandheldEntertainment", "Uselaptop": "HandheldEntertainment",
    "Usetablet": "HandheldEntertainment", "Usetelephone": "HandheldEntertainment",
    "WatchTV": "HandheldEntertainment",
    "Takepills": "Medication",
}

X = np.load(FEATURE_DIR / "X_60_axis_blocks.npy", mmap_mode="r")
y = np.load(FEATURE_DIR / "y.npy")
labels = np.load(FEATURE_DIR / "labels.npy", allow_pickle=True).astype(str)
metadata = pd.read_csv(PROJECT_DIR / "toyota_clean_metadata.csv")
video_names = metadata["video_name"].astype(str).to_numpy()
if X.shape != (len(metadata), 60, 13, 3):
    raise ValueError(f"Unexpected corrected skeleton shape: {X.shape}")
if not np.array_equal(labels[y], metadata["activity"].to_numpy()):
    raise ValueError("Labels do not align with metadata rows.")
if set(labels) != set(FAMILY_PREFIX):
    raise ValueError(f"Family map mismatch. Missing={set(labels)-set(FAMILY_PREFIX)}, extra={set(FAMILY_PREFIX)-set(labels)}")

cache_features = OBJECT_CACHE_DIR / "temporal_object_interaction_features.npy"
cache_names = OBJECT_CACHE_DIR / "temporal_object_video_names.npy"
if not cache_features.is_file() or not cache_names.is_file():
    raise FileNotFoundError("The completed YOLO11n temporal feature cache is required.")
object_names = np.load(cache_names, allow_pickle=True).astype(str)
object_features = np.load(cache_features, mmap_mode="r")
if not np.array_equal(object_names, video_names) or object_features.shape[0] != len(metadata):
    raise ValueError("Cached object feature rows do not align with metadata.")

subjects = metadata["video_name"].str.extract(r"_p(\d+)_r\d+_v\d+_c\d+", expand=False).str.zfill(2)
if subjects.isna().any():
    raise ValueError("Some video names do not contain a subject ID.")
usable = metadata["usable_frames"].ge(MIN_USABLE_FRAMES).to_numpy()
train_mask = usable & subjects.isin(TRAIN_SUBJECTS - VALIDATION_SUBJECTS).to_numpy()
validation_mask = usable & subjects.isin(VALIDATION_SUBJECTS).to_numpy()
test_mask = usable & ~subjects.isin(TRAIN_SUBJECTS).to_numpy()
if np.any(train_mask & validation_mask) or np.any(train_mask & test_mask) or np.any(validation_mask & test_mask):
    raise AssertionError("Train, validation, and test splits overlap.")

family_names = np.array(sorted(set(FAMILY_PREFIX.values())))
family_index = {name: i for i, name in enumerate(family_names)}
class_family = np.array([family_index[FAMILY_PREFIX[name]] for name in labels], dtype=np.int32)
y_family = class_family[y]
train_counts = np.bincount(y[train_mask], minlength=len(labels)).astype(np.float32)
validation_counts = np.bincount(y[validation_mask], minlength=len(labels))
if (train_counts == 0).any() or (validation_counts == 0).any():
    raise ValueError("Every fine activity must appear in train and validation.")

# Retain the previously successful moderate sqrt weights for the fine labels.
fine_weights = np.sqrt(train_counts.max() / train_counts)
fine_weights /= np.average(fine_weights, weights=train_counts)
pd.DataFrame({
    "activity": labels,
    "family": [FAMILY_PREFIX[name] for name in labels],
    "train_videos": train_counts.astype(int),
    "validation_videos": validation_counts,
    "fine_class_weight": fine_weights,
}).to_csv(OUTPUT_DIR / "class_counts.csv", index=False)

def pose_and_motion(values):
    values = np.asarray(values, dtype=np.float32)
    return np.concatenate([values, np.diff(values, axis=1, prepend=values[:, :1])], axis=-1)

X_train_pose = pose_and_motion(X[train_mask])
X_validation_pose = pose_and_motion(X[validation_mask])
X_test_pose = pose_and_motion(X[test_mask])
X_train_objects = np.asarray(object_features[train_mask], dtype=np.float32)
X_validation_objects = np.asarray(object_features[validation_mask], dtype=np.float32)
X_test_objects = np.asarray(object_features[test_mask], dtype=np.float32)
y_train, y_validation, y_test = y[train_mask], y[validation_mask], y[test_mask]
y_train_family = y_family[train_mask]
y_validation_family = y_family[validation_mask]

keras.utils.set_random_seed(SEED)
regularizer = keras.regularizers.l2(1e-4)
pose_input = keras.Input(shape=(60, 13, 6), name="pose_motion")
pose_norm = layers.Normalization(axis=-1, name="pose_normalization")
pose_norm.adapt(X_train_pose)
pose = layers.GaussianNoise(0.03)(pose_norm(pose_input))
pose = layers.TimeDistributed(layers.Flatten())(pose)
pose = layers.Conv1D(64, 3, padding="same", activation="relu", kernel_regularizer=regularizer)(pose)
pose = layers.MaxPooling1D(2)(pose)
pose = layers.Bidirectional(layers.LSTM(64, return_sequences=True, kernel_regularizer=regularizer))(pose)
pose = layers.Dropout(0.45)(pose)
pose = layers.LSTM(32, kernel_regularizer=regularizer)(pose)
pose = layers.Dropout(0.35)(pose)

object_input = keras.Input(shape=(object_features.shape[1], object_features.shape[2]), name="temporal_hand_object_context")
context = layers.Conv1D(64, 3, padding="same", activation="relu", kernel_regularizer=regularizer)(object_input)
context = layers.Bidirectional(layers.GRU(32, return_sequences=True, kernel_regularizer=regularizer))(context)
context = layers.GlobalAveragePooling1D()(context)
context = layers.Dropout(0.30)(context)
context = layers.Dense(64, activation="relu", kernel_regularizer=regularizer)(context)

shared = layers.Concatenate()([pose, context])
shared = layers.Dense(128, activation="relu", kernel_regularizer=regularizer)(shared)
shared = layers.Dropout(0.40)(shared)
activity_output = layers.Dense(len(labels), activation="softmax", name="activity")(shared)
family_output = layers.Dense(len(family_names), activation="softmax", name="family")(shared)
model = keras.Model([pose_input, object_input], {"activity": activity_output, "family": family_output}, name="activity_v14_hierarchical")
model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.0003, clipnorm=1.0),
    loss={"activity": "sparse_categorical_crossentropy", "family": "sparse_categorical_crossentropy"},
    loss_weights={"activity": 1.0, "family": AUXILIARY_FAMILY_LOSS_WEIGHT},
    metrics={"activity": ["accuracy"], "family": ["accuracy"]},
)

class ValidationMacroF1(keras.callbacks.Callback):
    def on_epoch_end(self, epoch, logs=None):
        outputs = self.model.predict([X_validation_pose, X_validation_objects], batch_size=64, verbose=0)
        probabilities = outputs["activity"]
        (logs if logs is not None else {})["val_activity_macro_f1"] = float(f1_score(
            y_validation, probabilities.argmax(axis=1), labels=np.arange(len(labels)),
            average="macro", zero_division=0,
        ))

checkpoint = OUTPUT_DIR / "best_activity_model_v14_hierarchical.keras"
callbacks = [
    ValidationMacroF1(),
    keras.callbacks.EarlyStopping(monitor="val_activity_macro_f1", mode="max", patience=8, min_delta=0.001, restore_best_weights=True),
    keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=3, min_lr=1e-5),
    keras.callbacks.ModelCheckpoint(str(checkpoint), monitor="val_activity_macro_f1", mode="max", save_best_only=True),
    keras.callbacks.CSVLogger(str(OUTPUT_DIR / "training_history.csv")),
]

print("Train/validation/test videos:", int(train_mask.sum()), int(validation_mask.sum()), int(test_mask.sum()))
print("Fine activities:", len(labels), "families:", family_names.tolist())
print("Family loss weight:", AUXILIARY_FAMILY_LOSS_WEIGHT)
history = model.fit(
    [X_train_pose, X_train_objects],
    {"activity": y_train, "family": y_train_family},
    validation_data=([X_validation_pose, X_validation_objects], {"activity": y_validation, "family": y_validation_family}),
    sample_weight={"activity": fine_weights[y_train], "family": np.ones(len(y_train), dtype=np.float32)},
    epochs=MAX_EPOCHS, batch_size=BATCH_SIZE, callbacks=callbacks, shuffle=True, verbose=2,
)

best_model = keras.models.load_model(checkpoint)
validation_probabilities = best_model.predict([X_validation_pose, X_validation_objects], batch_size=64, verbose=0)["activity"]
test_probabilities = best_model.predict([X_test_pose, X_test_objects], batch_size=64, verbose=0)["activity"]
validation_predictions = validation_probabilities.argmax(axis=1)
test_predictions = test_probabilities.argmax(axis=1)
validation_accuracy = float(np.mean(validation_predictions == y_validation))
validation_macro_f1 = float(f1_score(y_validation, validation_predictions, labels=np.arange(len(labels)), average="macro", zero_division=0))
test_accuracy = float(np.mean(test_predictions == y_test))
test_macro_f1 = float(f1_score(y_test, test_predictions, labels=np.arange(len(labels)), average="macro", zero_division=0))
pd.DataFrame(classification_report(y_validation, validation_predictions, labels=np.arange(len(labels)), target_names=labels.tolist(), output_dict=True, zero_division=0)).transpose().to_csv(OUTPUT_DIR / "validation_report.csv")
pd.DataFrame(classification_report(y_test, test_predictions, labels=np.arange(len(labels)), target_names=labels.tolist(), output_dict=True, zero_division=0)).transpose().to_csv(OUTPUT_DIR / "test_report.csv")
pd.DataFrame(confusion_matrix(y_test, test_predictions, labels=np.arange(len(labels))), index=labels, columns=labels).to_csv(OUTPUT_DIR / "confusion_matrix.csv")
test_manifest = metadata.loc[test_mask, ["video_name", "activity"]].copy()
test_manifest["subject"] = subjects[test_mask].to_numpy()
test_manifest["predicted_activity"] = labels[test_predictions]
test_manifest["confidence"] = test_probabilities.max(axis=1)
test_manifest.to_csv(OUTPUT_DIR / "test_predictions.csv", index=False)

summary = {
    "family_names": family_names.tolist(),
    "auxiliary_family_loss_weight": AUXILIARY_FAMILY_LOSS_WEIGHT,
    "epochs": len(history.history["loss"]),
    "best_validation_epoch": int(np.argmax(history.history["val_activity_macro_f1"]) + 1),
    "validation_accuracy": validation_accuracy,
    "validation_macro_f1": validation_macro_f1,
    "test_accuracy": test_accuracy,
    "test_macro_f1": test_macro_f1,
    "test_videos": int(len(y_test)),
}
(OUTPUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print("Training epochs:", summary["epochs"], "best validation epoch:", summary["best_validation_epoch"])
print(f"Validation accuracy: {validation_accuracy * 100:.2f}%")
print(f"Validation macro-F1: {validation_macro_f1:.4f}")
print(f"Test accuracy: {test_accuracy * 100:.2f}%")
print(f"Test macro-F1: {test_macro_f1:.4f}")
print("Saved model and reports to:", OUTPUT_DIR)
