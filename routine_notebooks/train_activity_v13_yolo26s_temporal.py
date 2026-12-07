"""Train a YOLO26s temporal pose and object activity model with rare-class weights.

Uses the corrected axis-block skeleton features and the cached, time-aligned
YOLO hand/object features. The validation and test subjects match notebook V4.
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

PROJECT_DIR = Path(__file__).resolve().parents[1]
FEATURE_DIR = PROJECT_DIR / "processed_skeletons"
NOTEBOOK_DIR = PROJECT_DIR / "routine_notebooks"
OBJECT_CACHE_DIR = NOTEBOOK_DIR / "outputs" / "activity_v13_yolo26s"
OUTPUT_DIR = NOTEBOOK_DIR / "outputs" / "activity_v13_yolo26s"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

X_path = FEATURE_DIR / "X_60_axis_blocks.npy"
X = np.load(X_path, mmap_mode="r")
y = np.load(FEATURE_DIR / "y.npy")
labels = np.load(FEATURE_DIR / "labels.npy", allow_pickle=True).astype(str)
metadata = pd.read_csv(PROJECT_DIR / "toyota_clean_metadata.csv")
video_names = metadata["video_name"].astype(str).to_numpy()

if X.shape != (len(metadata), 60, 13, 3):
    raise ValueError(f"Unexpected corrected skeleton shape: {X.shape}")
if not np.array_equal(labels[y], metadata["activity"].to_numpy()):
    raise ValueError("Labels do not align with metadata rows.")

object_feature_path = OBJECT_CACHE_DIR / "temporal_object_interaction_features.npy"
object_names_path = OBJECT_CACHE_DIR / "temporal_object_video_names.npy"
completion_path = OBJECT_CACHE_DIR / "feature_cache_complete.json"
if not object_feature_path.is_file() or not object_names_path.is_file():
    raise FileNotFoundError("Run the YOLO26s temporal feature extraction first.")
if not completion_path.is_file() or not json.loads(completion_path.read_text(encoding="utf-8")).get("complete"):
    raise RuntimeError("The YOLO26s object feature extraction is incomplete; resume it before training.")
object_names = np.load(object_names_path, allow_pickle=True).astype(str)
object_features = np.load(object_feature_path, mmap_mode="r")
if not np.array_equal(object_names, video_names):
    raise ValueError("Cached object features are not in the current metadata order.")
if object_features.shape[0] != len(metadata) or object_features.ndim != 3:
    raise ValueError(f"Unexpected object feature shape: {object_features.shape}")

subjects = metadata["video_name"].str.extract(
    r"_p(\d+)_r\d+_v\d+_c\d+", expand=False
).str.zfill(2)
if subjects.isna().any():
    raise ValueError("Some video names do not contain a subject ID.")

usable = metadata["usable_frames"].ge(MIN_USABLE_FRAMES).to_numpy()
train_mask = usable & subjects.isin(TRAIN_SUBJECTS - VALIDATION_SUBJECTS).to_numpy()
validation_mask = usable & subjects.isin(VALIDATION_SUBJECTS).to_numpy()
test_mask = usable & ~subjects.isin(TRAIN_SUBJECTS).to_numpy()
if np.any(train_mask & validation_mask) or np.any(train_mask & test_mask) or np.any(validation_mask & test_mask):
    raise AssertionError("Train, validation, and test splits overlap.")

train_counts = np.bincount(y[train_mask], minlength=len(labels)).astype(np.float32)
validation_counts = np.bincount(y[validation_mask], minlength=len(labels))
if (train_counts == 0).any() or (validation_counts == 0).any():
    raise ValueError("Every activity must appear in both train and validation.")

# Square-root inverse-frequency weights lift rare activities without the
# severe accuracy loss seen with more aggressive weighting.
class_weights_array = np.sqrt(train_counts.max() / train_counts)
class_weights_array /= np.average(class_weights_array, weights=train_counts)
class_weights = dict(enumerate(class_weights_array.astype(float)))
pd.DataFrame({
    "activity": labels,
    "train_videos": train_counts.astype(int),
    "validation_videos": validation_counts,
    "training_class_weight": [class_weights[i] for i in range(len(labels))],
}).to_csv(OUTPUT_DIR / "class_counts.csv", index=False)

def pose_and_motion(values):
    values = np.asarray(values, dtype=np.float32)
    motion = np.diff(values, axis=1, prepend=values[:, :1])
    return np.concatenate([values, motion], axis=-1)


X_train_pose = pose_and_motion(X[train_mask])
X_validation_pose = pose_and_motion(X[validation_mask])
X_test_pose = pose_and_motion(X[test_mask])
X_train_objects = np.asarray(object_features[train_mask], dtype=np.float32)
X_validation_objects = np.asarray(object_features[validation_mask], dtype=np.float32)
X_test_objects = np.asarray(object_features[test_mask], dtype=np.float32)
y_train, y_validation, y_test = y[train_mask], y[validation_mask], y[test_mask]

keras.utils.set_random_seed(SEED)
regularizer = keras.regularizers.l2(1e-4)
pose_input = keras.Input(shape=(60, 13, 6), name="pose_motion")
pose_normalization = layers.Normalization(axis=-1, name="pose_normalization")
pose_normalization.adapt(X_train_pose)
pose = pose_normalization(pose_input)
pose = layers.GaussianNoise(0.03)(pose)
pose = layers.TimeDistributed(layers.Flatten())(pose)
pose = layers.Conv1D(64, 3, padding="same", activation="relu", kernel_regularizer=regularizer)(pose)
pose = layers.MaxPooling1D(2)(pose)
pose = layers.Bidirectional(layers.LSTM(64, return_sequences=True, kernel_regularizer=regularizer))(pose)
pose = layers.Dropout(0.45)(pose)
pose = layers.LSTM(32, kernel_regularizer=regularizer)(pose)
pose = layers.Dropout(0.35)(pose)

object_input = keras.Input(
    shape=(object_features.shape[1], object_features.shape[2]),
    name="temporal_hand_object_context",
)
context = layers.Conv1D(64, 3, padding="same", activation="relu", kernel_regularizer=regularizer)(object_input)
context = layers.Bidirectional(layers.GRU(32, return_sequences=True, kernel_regularizer=regularizer))(context)
context = layers.GlobalAveragePooling1D()(context)
context = layers.Dropout(0.30)(context)
context = layers.Dense(64, activation="relu", kernel_regularizer=regularizer)(context)

combined = layers.Concatenate()([pose, context])
combined = layers.Dense(128, activation="relu", kernel_regularizer=regularizer)(combined)
combined = layers.Dropout(0.40)(combined)
output = layers.Dense(len(labels), activation="softmax", name="activity")(combined)
model = keras.Model([pose_input, object_input], output, name="activity_v13_yolo26s")
model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.0003, clipnorm=1.0),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)


class ValidationMacroF1(keras.callbacks.Callback):
    def on_epoch_end(self, epoch, logs=None):
        logs = logs if logs is not None else {}
        probabilities = self.model.predict(
            [X_validation_pose, X_validation_objects], batch_size=64, verbose=0
        )
        logs["val_macro_f1"] = float(f1_score(
            y_validation,
            probabilities.argmax(axis=1),
            labels=np.arange(len(labels)),
            average="macro",
            zero_division=0,
        ))


checkpoint = OUTPUT_DIR / "best_activity_model_v13_yolo26s_temporal.keras"
callbacks = [
    ValidationMacroF1(),
    keras.callbacks.EarlyStopping(
        monitor="val_macro_f1", mode="max", patience=8,
        min_delta=0.001, restore_best_weights=True,
    ),
    keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss", factor=0.5, patience=3, min_lr=1e-5,
    ),
    keras.callbacks.ModelCheckpoint(
        str(checkpoint), monitor="val_macro_f1", mode="max", save_best_only=True,
    ),
    keras.callbacks.CSVLogger(str(OUTPUT_DIR / "training_history.csv")),
]

print("Train videos:", int(train_mask.sum()), "subjects:", sorted(subjects[train_mask].unique()))
print("Validation videos:", int(validation_mask.sum()), "subjects:", sorted(subjects[validation_mask].unique()))
print("Test videos:", int(test_mask.sum()), "subjects:", sorted(subjects[test_mask].unique()))
print("Activity classes:", len(labels), "object features:", object_features.shape[1:])
print("Class weight range:", round(min(class_weights.values()), 3), "to", round(max(class_weights.values()), 3))

history = model.fit(
    [X_train_pose, X_train_objects], y_train,
    validation_data=([X_validation_pose, X_validation_objects], y_validation),
    epochs=MAX_EPOCHS,
    batch_size=BATCH_SIZE,
    class_weight=class_weights,
    callbacks=callbacks,
    shuffle=True,
    verbose=2,
)

best_model = keras.models.load_model(checkpoint)
validation_probabilities = best_model.predict(
    [X_validation_pose, X_validation_objects], batch_size=64, verbose=0
)
test_probabilities = best_model.predict(
    [X_test_pose, X_test_objects], batch_size=64, verbose=0
)
validation_predictions = validation_probabilities.argmax(axis=1)
test_predictions = test_probabilities.argmax(axis=1)
validation_accuracy = float(np.mean(validation_predictions == y_validation))
validation_macro_f1 = float(f1_score(
    y_validation, validation_predictions, labels=np.arange(len(labels)),
    average="macro", zero_division=0,
))
test_accuracy = float(np.mean(test_predictions == y_test))
test_macro_f1 = float(f1_score(
    y_test, test_predictions, labels=np.arange(len(labels)),
    average="macro", zero_division=0,
))

validation_report = classification_report(
    y_validation, validation_predictions, labels=np.arange(len(labels)),
    target_names=labels.tolist(), output_dict=True, zero_division=0,
)
test_report = classification_report(
    y_test, test_predictions, labels=np.arange(len(labels)),
    target_names=labels.tolist(), output_dict=True, zero_division=0,
)
pd.DataFrame(validation_report).transpose().to_csv(OUTPUT_DIR / "validation_report.csv")
pd.DataFrame(test_report).transpose().to_csv(OUTPUT_DIR / "test_report.csv")

test_manifest = metadata.loc[test_mask, ["video_name", "activity"]].copy()
test_manifest["subject"] = subjects[test_mask].to_numpy()
test_manifest["predicted_activity"] = labels[test_predictions]
test_manifest["confidence"] = test_probabilities.max(axis=1)
test_manifest.to_csv(OUTPUT_DIR / "test_predictions.csv", index=False)
confusion = confusion_matrix(y_test, test_predictions, labels=np.arange(len(labels)))
pd.DataFrame(confusion, index=labels, columns=labels).to_csv(OUTPUT_DIR / "confusion_matrix.csv")

best_epoch = int(np.argmax(history.history["val_macro_f1"]) + 1)
print("Completed epochs:", len(history.history["loss"]))
print("Best validation epoch:", best_epoch)
print(f"Validation accuracy: {validation_accuracy * 100:.2f}%")
print(f"Validation macro-F1: {validation_macro_f1:.4f}")
print(f"Test accuracy: {test_accuracy * 100:.2f}%")
print(f"Test macro-F1: {test_macro_f1:.4f}")
print("Saved model and reports to:", OUTPUT_DIR)
