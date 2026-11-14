"""Train a subject-held-out pose + temporal hand/object activity model."""

from pathlib import Path
import json

import cv2
import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import classification_report, f1_score
from tensorflow import keras
from tensorflow.keras import layers
from ultralytics import YOLO


PROJECT_DIR = Path(__file__).resolve().parents[1]
FEATURE_DIR = PROJECT_DIR / "processed_skeletons"
NOTEBOOK_DIR = PROJECT_DIR / "routine_notebooks"
OUTPUT_DIR = NOTEBOOK_DIR / "outputs" / "activity_v9_normalized"
FEATURE_CACHE_DIR = NOTEBOOK_DIR / "outputs" / "activity_v8_temporal_interaction"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
VIDEO_DIR = PROJECT_DIR / "toyota_datasets" / "trimmed" / "toyota_smarthome_mp4" / "mp4"
VALIDATION_SUBJECTS = {"07", "09", "12"}
SAMPLED_FRAMES = 4
DETECTION_SIZE = 320
MIN_KEYPOINT_CONFIDENCE = 0.20

X_original = np.load(FEATURE_DIR / "X_60.npy", mmap_mode="r")
y = np.load(FEATURE_DIR / "y.npy")
labels = np.load(FEATURE_DIR / "labels.npy", allow_pickle=True).astype(str)
metadata = pd.read_csv(PROJECT_DIR / "toyota_clean_metadata.csv")
video_names = metadata["video_name"].astype(str).to_numpy()

if X_original.shape != (len(metadata), 60, 13, 3):
    raise ValueError(f"Unexpected pose feature shape: {X_original.shape}")
if not np.array_equal(labels[y], metadata["activity"].to_numpy()):
    raise ValueError("Pose labels do not align with the metadata rows.")

subjects = metadata["video_name"].str.extract(
    r"_p(\d+)_r\d+_v\d+_c\d+", expand=False
).str.zfill(2)
if subjects.isna().any():
    raise ValueError("Some video names do not contain a subject ID.")

usable = metadata["usable_frames"].ge(10).to_numpy()
validation_mask = usable & subjects.isin(VALIDATION_SUBJECTS).to_numpy()
train_mask = usable & ~subjects.isin(VALIDATION_SUBJECTS).to_numpy()
work_mask = train_mask | validation_mask

if set(subjects[validation_mask]) != VALIDATION_SUBJECTS:
    raise ValueError("One or more requested validation subjects are missing.")

cache_path = FEATURE_CACHE_DIR / "temporal_object_interaction_features.npy"
names_path = FEATURE_CACHE_DIR / "temporal_object_video_names.npy"
feature_meta_path = FEATURE_CACHE_DIR / "temporal_object_feature_names.json"

cached_names = (
    np.load(names_path, allow_pickle=True).astype(str)
    if names_path.is_file()
    else np.array([], dtype=str)
)

if cache_path.is_file() and np.array_equal(cached_names, video_names):
    object_features = np.load(cache_path, mmap_mode="r")
    if (object_features.shape[0] != len(metadata)
            or object_features.ndim != 3
            or object_features.shape[1] != SAMPLED_FRAMES
            or object_features.shape[2] % 2 != 0):
        raise ValueError("Cached temporal object features have an unexpected shape.")
    if not feature_meta_path.is_file():
        raise ValueError("Cached object features have no feature-name manifest.")
    feature_names = json.loads(feature_meta_path.read_text(encoding="utf-8"))
    print("Loaded cached temporally aligned hand/object features.")
else:
    object_detector = YOLO(str(NOTEBOOK_DIR / "yolo11n.pt"))
    pose_detector = YOLO(str(NOTEBOOK_DIR / "yolo11n-pose.pt"))

    names_by_id = object_detector.names
    person_class_id = next(
        int(class_id) for class_id, name in names_by_id.items() if name == "person"
    )
    object_ids = [
        int(class_id) for class_id in sorted(names_by_id)
        if names_by_id[class_id] != "person"
    ]
    object_column = {class_id: column for column, class_id in enumerate(object_ids)}
    object_count = len(object_ids)
    context_width = object_count * 2
    feature_names = [
        f"{names_by_id[class_id]}_presence" for class_id in object_ids
    ] + [
        f"{names_by_id[class_id]}_hand_proximity" for class_id in object_ids
    ]

    object_features = np.lib.format.open_memmap(
        cache_path,
        mode="w+",
        dtype=np.float32,
        shape=(len(metadata), SAMPLED_FRAMES, context_width),
    )
    object_features[:] = 0.0
    missing_videos = 0
    processed_videos = 0

    for row_index in np.flatnonzero(work_mask):
        capture = cv2.VideoCapture(str(VIDEO_DIR / video_names[row_index]))
        if not capture.isOpened():
            capture.release()
            missing_videos += 1
            continue

        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        frame_indices = np.linspace(
            0, max(frame_count - 1, 0), SAMPLED_FRAMES, dtype=int
        )
        frames = []
        sample_slots = []
        for sample_index, frame_index in enumerate(frame_indices):
            capture.set(cv2.CAP_PROP_POS_FRAMES, int(frame_index))
            ok, frame = capture.read()
            if ok:
                frames.append(frame)
                sample_slots.append(sample_index)
        capture.release()
        if not frames:
            missing_videos += 1
            continue

        object_results = object_detector(
            frames, verbose=False, conf=0.05, imgsz=DETECTION_SIZE
        )
        pose_results = pose_detector(
            frames, verbose=False, conf=0.10, imgsz=DETECTION_SIZE
        )

        for local_index, (object_result, pose_result) in enumerate(
            zip(object_results, pose_results)
        ):
            slot = sample_slots[local_index]
            target = object_features[row_index, slot]
            presence = target[:object_count]
            hand_proximity = target[object_count:]

            person_box = None
            person_width = person_height = 1.0
            wrists = []

            if pose_result.boxes is not None and len(pose_result.boxes) > 0:
                pose_conf = pose_result.boxes.conf.cpu().numpy()
                person_index = int(np.argmax(pose_conf))
                person_box = pose_result.boxes.xyxy[person_index].cpu().numpy()
                person_width = max(float(person_box[2] - person_box[0]), 1.0)
                person_height = max(float(person_box[3] - person_box[1]), 1.0)

                if pose_result.keypoints is not None:
                    wrist_xy = pose_result.keypoints.xy[person_index].cpu().numpy()
                    wrist_conf = pose_result.keypoints.conf
                    if wrist_conf is not None:
                        wrist_conf = wrist_conf[person_index].cpu().numpy()
                    else:
                        wrist_conf = np.ones(len(wrist_xy), dtype=np.float32)
                    for wrist_index in (9, 10):  # COCO left and right wrist
                        if wrist_index < len(wrist_xy) and wrist_conf[wrist_index] >= MIN_KEYPOINT_CONFIDENCE:
                            wrists.append(wrist_xy[wrist_index])

            boxes = object_result.boxes
            if boxes is None or len(boxes) == 0:
                continue

            classes = boxes.cls.cpu().numpy().astype(int)
            confidences = boxes.conf.cpu().numpy()
            xyxy = boxes.xyxy.cpu().numpy()
            for class_id, confidence, box in zip(classes, confidences, xyxy):
                if class_id == person_class_id or class_id not in object_column:
                    continue
                column = object_column[class_id]
                presence[column] = max(presence[column], float(confidence))

                object_center = np.array(
                    [(box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0],
                    dtype=np.float32,
                )
                if wrists:
                    anchors = wrists
                elif person_box is not None:
                    anchors = [np.array([
                        (person_box[0] + person_box[2]) / 2.0,
                        (person_box[1] + person_box[3]) / 2.0,
                    ], dtype=np.float32)]
                else:
                    anchors = []

                if anchors:
                    distances = [
                        np.sqrt(
                            ((object_center[0] - anchor[0]) / person_width) ** 2
                            + ((object_center[1] - anchor[1]) / person_height) ** 2
                        )
                        for anchor in anchors
                    ]
                    score = float(confidence) * float(np.exp(-0.5 * min(distances) ** 2))
                    hand_proximity[column] = max(hand_proximity[column], score)

        processed_videos += 1
        if processed_videos % 250 == 0:
            print(f"Extracted temporal interaction features for {processed_videos} videos")

    object_features.flush()
    np.save(names_path, video_names)
    feature_meta_path.write_text(
        json.dumps(feature_names, indent=2), encoding="utf-8"
    )
    print("Videos without readable frames:", missing_videos)
    print("Saved temporal interaction feature cache:", cache_path)

object_count = object_features.shape[2] // 2
feature_names = json.loads(feature_meta_path.read_text(encoding="utf-8"))

X_pose = np.asarray(X_original, dtype=np.float32).reshape(
    -1, 60, 3, 13
).transpose(0, 1, 3, 2).copy()
if not np.isfinite(X_pose[work_mask]).all():
    raise ValueError("Pose features contain non-finite values.")

def position_and_motion(values):
    motion = np.diff(values, axis=1, prepend=values[:, :1])
    return np.concatenate([values, motion], axis=-1)


X_train_pose = position_and_motion(X_pose[train_mask])
X_validation_pose = position_and_motion(X_pose[validation_mask])
X_train_objects = np.asarray(object_features[train_mask], dtype=np.float32)
X_validation_objects = np.asarray(object_features[validation_mask], dtype=np.float32)
y_train = y[train_mask]
y_validation = y[validation_mask]
class_count = len(labels)
train_counts = np.bincount(y_train, minlength=class_count)
validation_counts = np.bincount(y_validation, minlength=class_count)
if (train_counts == 0).any() or (validation_counts == 0).any():
    raise ValueError("Every activity must appear in both train and validation.")

sqrt_weights = np.sqrt(train_counts.max() / train_counts)
sqrt_weights /= np.average(sqrt_weights, weights=train_counts)
class_weights = dict(enumerate(sqrt_weights.astype(float)))

pd.DataFrame({
    "activity": labels,
    "train_videos": train_counts,
    "validation_videos": validation_counts,
    "training_class_weight": [class_weights[i] for i in range(class_count)],
}).to_csv(OUTPUT_DIR / "class_counts.csv", index=False)

split = metadata[["video_name", "activity"]].copy()
split["subject"] = subjects
split["split"] = "excluded_short"
split.loc[train_mask, "split"] = "train"
split.loc[validation_mask, "split"] = "validation"
split.to_csv(OUTPUT_DIR / "split_manifest.csv", index=False)


class ValidationMacroF1(keras.callbacks.Callback):
    def on_epoch_end(self, epoch, logs=None):
        logs = logs if logs is not None else {}
        probabilities = self.model.predict(
            [X_validation_pose, X_validation_objects], batch_size=64, verbose=0
        )
        logs["val_macro_f1"] = float(f1_score(
            y_validation,
            probabilities.argmax(axis=1),
            labels=np.arange(class_count),
            average="macro",
            zero_division=0,
        ))


keras.utils.set_random_seed(42)
regularizer = keras.regularizers.l2(1e-4)

pose_input = keras.Input(shape=(60, 13, 6), name="pose_motion")
pose = layers.Normalization(axis=-1, name="pose_normalization")
pose.adapt(X_train_pose)
pose = pose(pose_input)
pose = layers.GaussianNoise(0.03, name="pose_noise")(pose)
pose = layers.TimeDistributed(layers.Flatten())(pose)
pose = layers.Conv1D(
    64, 3, padding="same", activation="relu", kernel_regularizer=regularizer
)(pose)
pose = layers.MaxPooling1D(2)(pose)
pose = layers.Bidirectional(layers.LSTM(
    64, return_sequences=True, kernel_regularizer=regularizer
))(pose)
pose = layers.Dropout(0.45)(pose)
pose = layers.LSTM(32, kernel_regularizer=regularizer)(pose)
pose = layers.Dropout(0.35)(pose)

objects_input = keras.Input(
    shape=(SAMPLED_FRAMES, object_count * 2), name="temporal_hand_object_context"
)
context = layers.Conv1D(
    64, 3, padding="same", activation="relu", kernel_regularizer=regularizer
)(objects_input)
context = layers.Bidirectional(layers.GRU(
    32, return_sequences=True, kernel_regularizer=regularizer
))(context)
context = layers.GlobalAveragePooling1D()(context)
context = layers.Dropout(0.30)(context)
context = layers.Dense(64, activation="relu", kernel_regularizer=regularizer)(context)

combined = layers.Concatenate()([pose, context])
combined = layers.Dense(128, activation="relu", kernel_regularizer=regularizer)(combined)
combined = layers.Dropout(0.40)(combined)
output = layers.Dense(class_count, activation="softmax", name="activity")(combined)
model = keras.Model(
    [pose_input, objects_input], output, name="activity_temporal_interaction_v8"
)
model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.0003),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)

checkpoint = OUTPUT_DIR / "best_activity_model_v9_normalized.keras"
callbacks = [
    ValidationMacroF1(),
    keras.callbacks.EarlyStopping(
        monitor="val_macro_f1", mode="max", patience=15, restore_best_weights=True
    ),
    keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss", factor=0.5, patience=5, min_lr=1e-5
    ),
    keras.callbacks.ModelCheckpoint(
        str(checkpoint), monitor="val_macro_f1", mode="max", save_best_only=True
    ),
    keras.callbacks.CSVLogger(str(OUTPUT_DIR / "training_history.csv")),
]

print("Training videos:", int(train_mask.sum()))
print("Validation videos:", int(validation_mask.sum()))
print("Validation subjects:", sorted(VALIDATION_SUBJECTS))
print("Activity classes:", class_count)
print("Object categories:", object_count)
print("Object feature frames per video:", SAMPLED_FRAMES)

history = model.fit(
    [X_train_pose, X_train_objects],
    y_train,
    validation_data=([X_validation_pose, X_validation_objects], y_validation),
    epochs=100,
    batch_size=32,
    class_weight=class_weights,
    callbacks=callbacks,
    shuffle=True,
)

best_model = keras.models.load_model(checkpoint)
probabilities = best_model.predict(
    [X_validation_pose, X_validation_objects], batch_size=64, verbose=0
)
predictions = probabilities.argmax(axis=1)
metrics = best_model.evaluate(
    [X_validation_pose, X_validation_objects],
    y_validation,
    batch_size=64,
    return_dict=True,
    verbose=0,
)
report = classification_report(
    y_validation,
    predictions,
    labels=np.arange(class_count),
    target_names=labels.tolist(),
    output_dict=True,
    zero_division=0,
)
pd.DataFrame(report).transpose().to_csv(OUTPUT_DIR / "validation_report.csv")

validation_predictions = metadata.loc[
    validation_mask, ["video_name", "activity"]
].copy()
validation_predictions["subject"] = subjects[validation_mask].to_numpy()
validation_predictions["predicted_activity"] = labels[predictions]
validation_predictions["confidence"] = probabilities.max(axis=1)
validation_predictions.to_csv(
    OUTPUT_DIR / "validation_predictions.csv", index=False
)

confusion = validation_predictions.loc[
    validation_predictions["activity"] != validation_predictions["predicted_activity"]
].groupby(["activity", "predicted_activity"]).size().sort_values(ascending=False)
confusion.rename("count").to_csv(OUTPUT_DIR / "top_confusions.csv")

# After reporting held-out performance, refit the same architecture on every
# usable labeled video for the final all-data checkpoint. The held-out report
# above remains tied to the checkpoint selected without subjects 07, 09, and 12.
best_epoch = int(np.argmax(history.history["val_macro_f1"]) + 1)
all_counts = np.bincount(y[usable], minlength=class_count)
all_weights = np.sqrt(all_counts.max() / all_counts)
all_weights /= np.average(all_weights, weights=all_counts)
all_class_weights = dict(enumerate(all_weights.astype(float)))

keras.utils.set_random_seed(43)
final_model = keras.models.clone_model(model)
final_model.get_layer("pose_normalization").adapt(X_all_pose)
final_model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.0003),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)
X_all_pose = position_and_motion(X_pose[usable])
X_all_objects = np.asarray(object_features[usable], dtype=np.float32)
final_history = final_model.fit(
    [X_all_pose, X_all_objects],
    y[usable],
    epochs=best_epoch,
    batch_size=32,
    class_weight=all_class_weights,
    shuffle=True,
    verbose=2,
)
final_model_path = OUTPUT_DIR / "final_activity_model_v9_normalized_all_data.keras"
final_model.save(final_model_path)
pd.DataFrame({
    "activity": labels,
    "all_usable_videos": all_counts,
    "final_training_class_weight": [all_class_weights[i] for i in range(class_count)],
}).to_csv(OUTPUT_DIR / "final_class_counts.csv", index=False)

print("Validation loss:", metrics["loss"])
print("Validation accuracy:", metrics["accuracy"])
print("Validation macro F1:", report["macro avg"]["f1-score"])
print("Validation weighted F1:", report["weighted avg"]["f1-score"])
print("Best validation epoch:", best_epoch)
print("Final all-data model:", final_model_path)
print("Saved V8 checkpoint and per-class report to:", OUTPUT_DIR)
