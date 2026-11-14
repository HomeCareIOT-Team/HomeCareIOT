from pathlib import Path
import sys

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import classification_report, f1_score
from tensorflow import keras
from tensorflow.keras import layers


PROJECT_DIR = Path(__file__).resolve().parents[1]
FEATURE_DIR = PROJECT_DIR / "processed_skeletons"
WEIGHT_MODE = sys.argv[1] if len(sys.argv) > 1 else "sqrt"
if WEIGHT_MODE not in {"sqrt", "balanced"}:
    raise ValueError("Weight mode must be 'sqrt' or 'balanced'.")
RUN_NAME = "activity_v5" if WEIGHT_MODE == "sqrt" else "activity_v5_balanced"
OUTPUT_DIR = PROJECT_DIR / "routine_notebooks" / "outputs" / RUN_NAME
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

X_original = np.load(FEATURE_DIR / "X_60.npy", mmap_mode="r")
y = np.load(FEATURE_DIR / "y.npy")
labels = np.load(FEATURE_DIR / "labels.npy", allow_pickle=True).astype(str)
metadata = pd.read_csv(PROJECT_DIR / "toyota_clean_metadata.csv")

if X_original.shape != (len(metadata), 60, 13, 3):
    raise ValueError(f"Unexpected feature shape: {X_original.shape}")
if not np.array_equal(labels[y], metadata["activity"].to_numpy()):
    raise ValueError("Feature labels do not align with the metadata rows.")

X = X_original.reshape(-1, 60, 3, 13).transpose(0, 1, 3, 2).copy()
if not np.isfinite(X).all():
    raise ValueError("Pose features contain non-finite values.")

subject = metadata["video_name"].str.extract(
    r"_p(\d+)_r\d+_v\d+_c\d+", expand=False
).str.zfill(2)
if subject.isna().any():
    raise ValueError("Some video names do not contain a subject ID.")

development_subjects = {"03", "04", "06", "07", "09", "12", "13", "15", "17", "19", "25"}
validation_subjects = {"06"}
usable = metadata["usable_frames"].ge(10).to_numpy()
train_mask = usable & subject.isin(development_subjects - validation_subjects).to_numpy()
validation_mask = usable & subject.isin(validation_subjects).to_numpy()

class_count = len(labels)
train_counts = np.bincount(y[train_mask], minlength=class_count)
validation_counts = np.bincount(y[validation_mask], minlength=class_count)
if (train_counts == 0).any():
    raise ValueError("At least one activity is missing from training.")
if (validation_counts == 0).any():
    missing = labels[validation_counts == 0].tolist()
    raise ValueError(f"Validation subject does not cover all classes: {missing}")


def position_and_motion(values):
    values = np.asarray(values, dtype=np.float32)
    motion = np.diff(values, axis=1, prepend=values[:, :1])
    return np.concatenate([values, motion], axis=-1)


X_train = position_and_motion(X[train_mask])
X_validation = position_and_motion(X[validation_mask])
y_train = y[train_mask]
y_validation = y[validation_mask]

if WEIGHT_MODE == "balanced":
    sample_weights = len(y_train) / (class_count * train_counts)
else:
    sample_weights = np.sqrt(train_counts.max() / train_counts)
    sample_weights /= np.average(sample_weights, weights=train_counts)
class_weights = dict(enumerate(sample_weights.astype(float)))

split = metadata[["video_name", "activity"]].copy()
split["subject"] = subject
split["split"] = "excluded"
split.loc[train_mask, "split"] = "train"
split.loc[validation_mask, "split"] = "validation"
split.to_csv(OUTPUT_DIR / "split_manifest.csv", index=False)
pd.DataFrame({
    "activity": labels,
    "train_videos": train_counts,
    "validation_videos": validation_counts,
    "training_class_weight": [class_weights[i] for i in range(class_count)],
}).to_csv(OUTPUT_DIR / "class_counts.csv", index=False)


class ValidationMacroF1(keras.callbacks.Callback):
    def __init__(self, features, targets, batch_size=64):
        super().__init__()
        self.features = features
        self.targets = targets
        self.batch_size = batch_size

    def on_epoch_end(self, epoch, logs=None):
        logs = logs if logs is not None else {}
        probabilities = self.model.predict(
            self.features, batch_size=self.batch_size, verbose=0
        )
        score = f1_score(
            self.targets,
            probabilities.argmax(axis=1),
            labels=np.arange(class_count),
            average="macro",
            zero_division=0,
        )
        logs["val_macro_f1"] = float(score)
        print(f" — val_macro_f1: {score:.4f}")


keras.utils.set_random_seed(42)
regularizer = keras.regularizers.l2(1e-4)
model = keras.Sequential([
    keras.Input(shape=(60, 13, 6)),
    layers.TimeDistributed(layers.Flatten()),
    layers.Conv1D(64, 3, padding="same", activation="relu",
                  kernel_regularizer=regularizer),
    layers.MaxPooling1D(2),
    layers.Bidirectional(layers.LSTM(
        64, return_sequences=True, kernel_regularizer=regularizer
    )),
    layers.Dropout(0.5),
    layers.LSTM(32, kernel_regularizer=regularizer),
    layers.Dropout(0.4),
    layers.Dense(class_count, activation="softmax"),
], name="activity_axis_blocks_v5")
model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.0003),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)

checkpoint = OUTPUT_DIR / "best_activity_model_v5.keras"
callbacks = [
    ValidationMacroF1(X_validation, y_validation),
    keras.callbacks.EarlyStopping(
        monitor="val_macro_f1", mode="max", patience=12,
        restore_best_weights=True,
    ),
    keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss", factor=0.5, patience=5, min_lr=1e-5,
    ),
    keras.callbacks.ModelCheckpoint(
        str(checkpoint), monitor="val_macro_f1", mode="max",
        save_best_only=True,
    ),
    keras.callbacks.CSVLogger(str(OUTPUT_DIR / "training_history.csv")),
]

print("Training videos:", int(train_mask.sum()))
print("Validation videos:", int(validation_mask.sum()))
print("Validation subjects:", sorted(validation_subjects))
print("Class-weight mode:", WEIGHT_MODE)
print("All activities present in train and validation.")

history = model.fit(
    X_train,
    y_train,
    validation_data=(X_validation, y_validation),
    epochs=100,
    batch_size=32,
    class_weight=class_weights,
    callbacks=callbacks,
    shuffle=True,
)

best_model = keras.models.load_model(checkpoint)
probabilities = best_model.predict(X_validation, batch_size=64, verbose=0)
predictions = probabilities.argmax(axis=1)
metrics = best_model.evaluate(
    X_validation, y_validation, batch_size=64, return_dict=True, verbose=0
)
report = classification_report(
    y_validation,
    predictions,
    labels=np.arange(class_count),
    target_names=labels.tolist(),
    output_dict=True,
    zero_division=0,
)
report_frame = pd.DataFrame(report).transpose()
report_frame.to_csv(OUTPUT_DIR / "validation_report.csv")
predictions_frame = split.loc[validation_mask, ["video_name", "subject", "activity"]].copy()
predictions_frame["predicted_activity"] = labels[predictions]
predictions_frame["confidence"] = probabilities.max(axis=1)
predictions_frame.to_csv(OUTPUT_DIR / "validation_predictions.csv", index=False)

print("Best validation macro F1:", max(history.history["val_macro_f1"]))
print("Validation loss:", metrics["loss"])
print("Validation accuracy:", metrics["accuracy"])
print("Validation macro F1:", report["macro avg"]["f1-score"])
print("Saved V5 checkpoint and validation reports to:", OUTPUT_DIR)
