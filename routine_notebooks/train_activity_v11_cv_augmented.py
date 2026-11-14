"""Train a smaller augmented model with subject-grouped cross-validation."""

from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from tensorflow import keras
from tensorflow.keras import layers


PROJECT_DIR = Path(__file__).resolve().parents[1]
FEATURE_DIR = PROJECT_DIR / "processed_skeletons"
NOTEBOOK_DIR = PROJECT_DIR / "routine_notebooks"
OUTPUT_DIR = NOTEBOOK_DIR / "outputs" / "activity_v11_cv_augmented"
FEATURE_CACHE_DIR = NOTEBOOK_DIR / "outputs" / "activity_v8_temporal_interaction"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
VALIDATION_SUBJECTS = {"07", "09", "12"}
SEED = 2026

keras.utils.set_random_seed(SEED)
metadata = pd.read_csv(PROJECT_DIR / "toyota_clean_metadata.csv")
y_all = np.load(FEATURE_DIR / "y.npy").astype(np.int32)
labels = np.load(FEATURE_DIR / "labels.npy", allow_pickle=True).astype(str)
X_original = np.load(FEATURE_DIR / "X_60.npy", mmap_mode="r")
objects_original = np.load(
    FEATURE_CACHE_DIR / "temporal_object_interaction_features.npy", mmap_mode="r"
)
subjects = metadata["video_name"].str.extract(
    r"_p(\d+)_r\d+_v\d+_c\d+", expand=False
).str.zfill(2).to_numpy()
usable = metadata["usable_frames"].ge(10).to_numpy()
heldout = usable & np.isin(subjects, sorted(VALIDATION_SUBJECTS))
development = usable & ~np.isin(subjects, sorted(VALIDATION_SUBJECTS))

if X_original.shape != (len(metadata), 60, 13, 3):
    raise ValueError(f"Unexpected pose array shape: {X_original.shape}")
if objects_original.shape[:2] != (len(metadata), 4):
    raise ValueError(f"Unexpected object feature shape: {objects_original.shape}")

X_pose = np.asarray(X_original, dtype=np.float32).reshape(
    -1, 60, 3, 13
).transpose(0, 1, 3, 2).copy()
pose_velocity = np.diff(X_pose, axis=1, prepend=X_pose[:, :1])
X_pose = np.concatenate([X_pose, pose_velocity], axis=-1)
X_objects = np.asarray(objects_original, dtype=np.float32)

X_dev_pose = X_pose[development]
X_dev_objects = X_objects[development]
y_dev = y_all[development]
groups = subjects[development]
X_hold_pose = X_pose[heldout]
X_hold_objects = X_objects[heldout]
y_hold = y_all[heldout]

if len(set(groups)) < 6:
    raise ValueError("Not enough training subjects for three-fold grouped CV.")


def class_weights_for(y):
    counts = np.bincount(y, minlength=len(labels)).astype(np.float32)
    weights = np.sqrt(counts.max() / np.maximum(counts, 1.0))
    weights /= np.average(weights, weights=counts)
    return weights.astype(np.float32)


def make_model(train_pose, train_objects, fold_seed):
    keras.utils.set_random_seed(fold_seed)
    regularizer = keras.regularizers.l2(2e-4)

    pose_input = keras.Input((60, 13, 6), name="pose_motion")
    pose_norm = layers.Normalization(axis=-1, name="pose_normalization")
    pose_norm.adapt(train_pose)
    pose = pose_norm(pose_input)
    pose = layers.GaussianNoise(0.02, name="pose_sensor_noise")(pose)
    pose = layers.TimeDistributed(layers.Flatten())(pose)
    pose = layers.Conv1D(
        48, 5, padding="same", activation="gelu", kernel_regularizer=regularizer
    )(pose)
    pose = layers.SpatialDropout1D(0.15)(pose)
    pose = layers.Conv1D(
        64, 3, padding="same", dilation_rate=2, activation="gelu",
        kernel_regularizer=regularizer,
    )(pose)
    pose = layers.SpatialDropout1D(0.15)(pose)
    pose = layers.Conv1D(
        64, 3, padding="same", dilation_rate=4, activation="gelu",
        kernel_regularizer=regularizer,
    )(pose)
    pose = layers.LayerNormalization()(pose)
    pose_avg = layers.GlobalAveragePooling1D()(pose)
    pose_max = layers.GlobalMaxPooling1D()(pose)
    pose = layers.Concatenate()([pose_avg, pose_max])
    pose = layers.Dense(64, activation="gelu", kernel_regularizer=regularizer)(pose)
    pose = layers.Dropout(0.35)(pose)

    object_input = keras.Input((4, X_objects.shape[-1]), name="temporal_object_context")
    # Object presence and proximity are already bounded confidence features;
    # normalizing sparse categories would amplify near-constant columns.
    context = layers.GaussianNoise(0.005, name="object_sensor_noise")(object_input)
    context = layers.Dense(32, activation="gelu", kernel_regularizer=regularizer)(context)
    context = layers.Conv1D(
        32, 3, padding="same", activation="gelu", kernel_regularizer=regularizer
    )(context)
    context = layers.GlobalAveragePooling1D()(context)
    context = layers.Dropout(0.25)(context)

    combined = layers.Concatenate()([pose, context])
    combined = layers.Dense(96, activation="gelu", kernel_regularizer=regularizer)(combined)
    combined = layers.Dropout(0.40)(combined)
    output = layers.Dense(len(labels), activation="softmax", name="activity")(combined)
    model = keras.Model([pose_input, object_input], output, name="activity_v11")
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=2e-4, clipnorm=1.0),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


class ValidationMacroF1(keras.callbacks.Callback):
    def __init__(self, validation_inputs, validation_targets):
        super().__init__()
        self.validation_inputs = validation_inputs
        self.validation_targets = validation_targets

    def on_epoch_end(self, epoch, logs=None):
        logs = logs if logs is not None else {}
        predictions = self.model.predict(self.validation_inputs, batch_size=64, verbose=0)
        logs["val_macro_f1"] = float(f1_score(
            self.validation_targets,
            predictions.argmax(axis=1),
            labels=np.arange(len(labels)),
            average="macro",
            zero_division=0,
        ))


cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEED)
fold_rows = []
best_epochs = []
for fold, (train_indices, valid_indices) in enumerate(
    cv.split(X_dev_pose, y_dev, groups), start=1
):
    train_pose, valid_pose = X_dev_pose[train_indices], X_dev_pose[valid_indices]
    train_objects, valid_objects = X_dev_objects[train_indices], X_dev_objects[valid_indices]
    train_y, valid_y = y_dev[train_indices], y_dev[valid_indices]
    weights = class_weights_for(train_y)
    model = make_model(train_pose, train_objects, SEED + fold)
    fold_path = OUTPUT_DIR / f"fold_{fold}_best.keras"
    callbacks = [
        ValidationMacroF1([valid_pose, valid_objects], valid_y),
        keras.callbacks.EarlyStopping(
            monitor="val_macro_f1", mode="max", patience=7,
            min_delta=0.002, restore_best_weights=True,
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=4, min_lr=2e-5,
        ),
        keras.callbacks.ModelCheckpoint(
            str(fold_path), monitor="val_macro_f1", mode="max", save_best_only=True,
        ),
    ]
    history = model.fit(
        [train_pose, train_objects],
        train_y,
        sample_weight=weights[train_y],
        validation_data=([valid_pose, valid_objects], valid_y),
        batch_size=64,
        epochs=40,
        shuffle=True,
        callbacks=callbacks,
        verbose=2,
    )
    fold_model = keras.models.load_model(fold_path)
    fold_predictions = fold_model.predict([valid_pose, valid_objects], batch_size=64, verbose=0).argmax(axis=1)
    fold_accuracy = float(np.mean(fold_predictions == valid_y))
    fold_macro = float(f1_score(
        valid_y, fold_predictions, labels=np.arange(len(labels)), average="macro", zero_division=0
    ))
    best_epoch = int(np.argmax(history.history["val_macro_f1"]) + 1)
    best_epochs.append(best_epoch)
    fold_rows.append({
        "fold": fold,
        "train_subjects": ",".join(sorted(set(groups[train_indices]))),
        "validation_subjects": ",".join(sorted(set(groups[valid_indices]))),
        "train_videos": len(train_indices),
        "validation_videos": len(valid_indices),
        "best_epoch": best_epoch,
        "accuracy": fold_accuracy,
        "macro_f1": fold_macro,
    })
    pd.DataFrame(fold_rows).to_csv(OUTPUT_DIR / "grouped_cv_results.csv", index=False)
    print(f"Fold {fold}: accuracy={fold_accuracy:.4f}, macro_f1={fold_macro:.4f}")
    del model, fold_model
    keras.backend.clear_session()

pd.DataFrame(fold_rows).to_csv(OUTPUT_DIR / "grouped_cv_results.csv", index=False)
selected_epochs = max(1, int(np.median(best_epochs)))
print("Grouped CV accuracy mean:", float(np.mean([r["accuracy"] for r in fold_rows])))
print("Grouped CV macro F1 mean:", float(np.mean([r["macro_f1"] for r in fold_rows])))
print("Refit epochs from CV median:", selected_epochs)

# Refit on all development subjects; keep subjects 07/09/12 out of fitting.
final_weights = class_weights_for(y_dev)
final_model = make_model(X_dev_pose, X_dev_objects, SEED + 100)
final_model.fit(
    [X_dev_pose, X_dev_objects],
    y_dev,
    sample_weight=final_weights[y_dev],
    batch_size=64,
    epochs=selected_epochs,
    verbose=2,
    shuffle=True,
)
final_model_path = OUTPUT_DIR / "best_activity_model_v11_cv_augmented.keras"
final_model.save(final_model_path)

held_probabilities = final_model.predict(
    [X_hold_pose, X_hold_objects], batch_size=64, verbose=0
)
held_predictions = held_probabilities.argmax(axis=1)
report = classification_report(
    y_hold,
    held_predictions,
    labels=np.arange(len(labels)),
    target_names=labels.tolist(),
    output_dict=True,
    zero_division=0,
)
pd.DataFrame(report).transpose().to_csv(OUTPUT_DIR / "heldout_report.csv")
prediction_table = metadata.loc[heldout, ["video_name", "activity"]].copy()
prediction_table["subject"] = subjects[heldout]
prediction_table["predicted_activity"] = labels[held_predictions]
prediction_table["confidence"] = held_probabilities.max(axis=1)
prediction_table.to_csv(OUTPUT_DIR / "heldout_predictions.csv", index=False)
np.save(OUTPUT_DIR / "heldout_probabilities.npy", held_probabilities)
print("Held-out accuracy:", report["accuracy"])
print("Held-out macro F1:", report["macro avg"]["f1-score"])
print("Held-out weighted F1:", report["weighted avg"]["f1-score"])
print("Saved V11 model and reports to:", OUTPUT_DIR)
