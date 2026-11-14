from pathlib import Path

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
OUTPUT_DIR = NOTEBOOK_DIR / "outputs" / "activity_v7_targeted"
VIDEO_DIR = PROJECT_DIR / "toyota_datasets" / "trimmed" / "toyota_smarthome_mp4" / "mp4"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

X_original = np.load(FEATURE_DIR / "X_60.npy", mmap_mode="r")
y = np.load(FEATURE_DIR / "y.npy")
labels = np.load(FEATURE_DIR / "labels.npy", allow_pickle=True).astype(str)
metadata = pd.read_csv(PROJECT_DIR / "toyota_clean_metadata.csv")
if X_original.shape != (len(metadata), 60, 13, 3):
    raise ValueError(f"Unexpected feature shape: {X_original.shape}")
if not np.array_equal(labels[y], metadata["activity"].to_numpy()):
    raise ValueError("Feature labels do not align with the metadata rows.")

X_pose = X_original.reshape(-1, 60, 3, 13).transpose(0, 1, 3, 2).copy()
if not np.isfinite(X_pose).all():
    raise ValueError("Pose features contain non-finite values.")

subjects = metadata["video_name"].str.extract(
    r"_p(\d+)_r\d+_v\d+_c\d+", expand=False
).str.zfill(2)
development_subjects = {"03", "04", "06", "07", "09", "12", "13", "15", "17", "19", "25"}
validation_subjects = {"06"}
usable = metadata["usable_frames"].ge(10).to_numpy()
train_mask = usable & subjects.isin(development_subjects - validation_subjects).to_numpy()
validation_mask = usable & subjects.isin(validation_subjects).to_numpy()
work_mask = train_mask | validation_mask

cache_path = OUTPUT_DIR / "object_context_features.npy"
names_path = OUTPUT_DIR / "object_context_video_names.npy"
video_names = metadata["video_name"].astype(str).to_numpy()
if cache_path.is_file() and names_path.is_file():
    cached_names = np.load(names_path, allow_pickle=True).astype(str)
else:
    cached_names = np.array([], dtype=str)

if np.array_equal(cached_names, video_names):
    object_features = np.load(cache_path, mmap_mode="r")
    if (object_features.ndim != 2 or object_features.shape[0] != len(metadata)
            or object_features.shape[1] % 2 != 0):
        raise ValueError("Cached object features have an unexpected shape.")
    print("Loaded cached YOLO context features.")
else:
    detector = YOLO(str(NOTEBOOK_DIR / "yolo11n.pt"))
    class_ids = sorted(detector.names)
    object_ids = [class_id for class_id in class_ids if detector.names[class_id] != "person"]
    object_column = {class_id: i for i, class_id in enumerate(object_ids)}
    person_class_id = next(class_id for class_id, name in detector.names.items() if name == "person")
    object_features = np.zeros((len(metadata), len(object_ids) * 2), dtype=np.float32)
    missing_videos = 0
    processed = 0

    for row_index in np.flatnonzero(work_mask):
        video_path = VIDEO_DIR / video_names[row_index]
        capture = cv2.VideoCapture(str(video_path))
        if not capture.isOpened():
            capture.release()
            missing_videos += 1
            continue
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        frames = []
        for fraction in (0.2, 0.5, 0.8):
            capture.set(cv2.CAP_PROP_POS_FRAMES, min(frame_count - 1, int(frame_count * fraction)))
            ok, frame = capture.read()
            if ok:
                frames.append(frame)
        capture.release()
        if not frames:
            missing_videos += 1
            continue

        results = detector(frames, verbose=False, conf=0.05, imgsz=320)
        presence = object_features[row_index, :len(object_ids)]
        interaction = object_features[row_index, len(object_ids):]
        for result in results:
            person_boxes = [box for box in result.boxes if int(box.cls[0]) == person_class_id]
            person_box = max(person_boxes, key=lambda box: float(box.conf[0]), default=None)
            if person_box is not None:
                px1, py1, px2, py2 = person_box.xyxy[0].cpu().numpy()
                person_width = max(float(px2 - px1), 1.0)
                person_height = max(float(py2 - py1), 1.0)
                person_center = np.array([(px1 + px2) / 2, (py1 + py2) / 2])
            for box in result.boxes:
                class_id = int(box.cls[0])
                if class_id == person_class_id or class_id not in object_column:
                    continue
                confidence = float(box.conf[0])
                column = object_column[class_id]
                presence[column] = max(presence[column], confidence)
                if person_box is not None:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    center = np.array([(x1 + x2) / 2, (y1 + y2) / 2])
                    distance = np.sqrt(
                        ((center[0] - person_center[0]) / person_width) ** 2
                        + ((center[1] - person_center[1]) / person_height) ** 2
                    )
                    score = confidence * np.exp(-0.5 * distance**2)
                    interaction[column] = max(interaction[column], score)
        processed += 1
        if processed % 250 == 0:
            print(f"Extracted object features for {processed} videos")

    np.save(cache_path, object_features)
    np.save(names_path, video_names)
    print("Videos without readable frames:", missing_videos)
    print("Saved YOLO context features:", cache_path)

object_count = object_features.shape[1] // 2
X_context = np.asarray(object_features, dtype=np.float32)

def position_and_motion(values):
    values = np.asarray(values, dtype=np.float32)
    motion = np.diff(values, axis=1, prepend=values[:, :1])
    return np.concatenate([values, motion], axis=-1)


X_train_pose = position_and_motion(X_pose[train_mask])
X_validation_pose = position_and_motion(X_pose[validation_mask])
X_train_context = X_context[train_mask]
X_validation_context = X_context[validation_mask]
y_train = y[train_mask]
y_validation = y[validation_mask]
class_count = len(labels)
train_counts = np.bincount(y_train, minlength=class_count)
validation_counts = np.bincount(y_validation, minlength=class_count)
if (train_counts == 0).any() or (validation_counts == 0).any():
    raise ValueError("Every activity must be present in both train and validation.")

sqrt_weights = np.sqrt(train_counts.max() / train_counts)
sqrt_weights /= np.average(sqrt_weights, weights=train_counts)
class_weights = dict(enumerate(sqrt_weights.astype(float)))

# Give extra emphasis to activities that were repeatedly missed in the V6
# held-out-subject report. Keep the adjustment modest to avoid overwhelming
# the frequency-based weights.
targeted_activities = {"Eat.Snack", "Pour.Frombottle", "Takepills", "Usetablet"}
activity_to_index = {activity: index for index, activity in enumerate(labels)}
for activity in targeted_activities:
    if activity not in activity_to_index:
        raise ValueError(f"Targeted activity is missing from labels: {activity}")
    class_weights[activity_to_index[activity]] *= 1.5
weight_mean = np.average(
    [class_weights[index] for index in range(class_count)], weights=train_counts
)
class_weights = {index: weight / weight_mean for index, weight in class_weights.items()}


class ValidationMacroF1(keras.callbacks.Callback):
    def on_epoch_end(self, epoch, logs=None):
        logs = logs if logs is not None else {}
        probabilities = self.model.predict(
            [X_validation_pose, X_validation_context], batch_size=64, verbose=0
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
pose_input = keras.Input(shape=(60, 13, 6), name="pose")
pose = layers.TimeDistributed(layers.Flatten())(pose_input)
pose = layers.Conv1D(64, 3, padding="same", activation="relu",
                     kernel_regularizer=regularizer)(pose)
pose = layers.MaxPooling1D(2)(pose)
pose = layers.Bidirectional(layers.LSTM(
    64, return_sequences=True, kernel_regularizer=regularizer
))(pose)
pose = layers.Dropout(0.5)(pose)
pose = layers.LSTM(32, kernel_regularizer=regularizer)(pose)
pose = layers.Dropout(0.4)(pose)

context_input = keras.Input(shape=(object_count * 2,), name="object_context")
context = layers.Dense(128, activation="relu", kernel_regularizer=regularizer)(context_input)
context = layers.Dropout(0.3)(context)
context = layers.Dense(64, activation="relu", kernel_regularizer=regularizer)(context)

combined = layers.Concatenate()([pose, context])
output = layers.Dense(class_count, activation="softmax")(combined)
model = keras.Model([pose_input, context_input], output, name="activity_pose_objects_v6")
model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.0003),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)

checkpoint = OUTPUT_DIR / "best_activity_model_v7_targeted.keras"
callbacks = [
    ValidationMacroF1(),
    keras.callbacks.EarlyStopping(
        monitor="val_macro_f1", mode="max", patience=12, restore_best_weights=True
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
print("Object context classes:", object_count)
print("Extra-weight activities:", sorted(targeted_activities))
print("Validation subject:", sorted(validation_subjects))
history = model.fit(
    [X_train_pose, X_train_context],
    y_train,
    validation_data=([X_validation_pose, X_validation_context], y_validation),
    epochs=100,
    batch_size=32,
    class_weight=class_weights,
    callbacks=callbacks,
    shuffle=True,
)

best_model = keras.models.load_model(checkpoint)
probabilities = best_model.predict(
    [X_validation_pose, X_validation_context], batch_size=64, verbose=0
)
predictions = probabilities.argmax(axis=1)
metrics = best_model.evaluate(
    [X_validation_pose, X_validation_context], y_validation,
    batch_size=64, return_dict=True, verbose=0,
)
report = classification_report(
    y_validation, predictions, labels=np.arange(class_count),
    target_names=labels.tolist(), output_dict=True, zero_division=0,
)
pd.DataFrame(report).transpose().to_csv(OUTPUT_DIR / "validation_report.csv")
validation_rows = metadata.loc[validation_mask, ["video_name", "activity"]].copy()
validation_rows["subject"] = subjects[validation_mask].to_numpy()
validation_rows["predicted_activity"] = labels[predictions]
validation_rows["confidence"] = probabilities.max(axis=1)
validation_rows.to_csv(OUTPUT_DIR / "validation_predictions.csv", index=False)
print("Validation loss:", metrics["loss"])
print("Validation accuracy:", metrics["accuracy"])
print("Validation macro F1:", report["macro avg"]["f1-score"])
print("Saved targeted-weight checkpoint and validation report to:", OUTPUT_DIR)
