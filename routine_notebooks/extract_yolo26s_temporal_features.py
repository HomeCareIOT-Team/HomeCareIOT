"""Extract YOLO26s object context for every video without changing old caches."""

from pathlib import Path
import json
import argparse

import cv2
import numpy as np
import pandas as pd
import torch
from ultralytics import YOLO


PROJECT_DIR = Path(__file__).resolve().parents[1]
NOTEBOOK_DIR = PROJECT_DIR / "routine_notebooks"
DEFAULT_OUTPUT_DIR = NOTEBOOK_DIR / "outputs" / "activity_v13_yolo26s"
parser = argparse.ArgumentParser()
parser.add_argument("--max-videos", type=int, default=None, help="Optional short throughput probe.")
parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
args = parser.parse_args()
OUTPUT_DIR = args.output_dir if args.output_dir.is_absolute() else PROJECT_DIR / args.output_dir
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
VIDEO_DIR = PROJECT_DIR / "toyota_datasets" / "trimmed" / "toyota_smarthome_mp4" / "mp4"
METADATA_PATH = PROJECT_DIR / "toyota_clean_metadata.csv"
DETECTOR_PATH = PROJECT_DIR / "yolo26s.pt"
POSE_PATH = NOTEBOOK_DIR / "yolo11n-pose.pt"
SAMPLED_FRAMES = 4
DETECTION_SIZE = 320
OBJECT_CONFIDENCE = 0.05
POSE_CONFIDENCE = 0.10
MIN_KEYPOINT_CONFIDENCE = 0.20
INFERENCE_BATCH = 16

metadata = pd.read_csv(METADATA_PATH)
video_names = metadata["video_name"].astype(str).to_numpy()
usable = metadata["usable_frames"].ge(10).to_numpy()
object_model = YOLO(str(DETECTOR_PATH))
pose_model = YOLO(str(POSE_PATH))

object_names = object_model.names
person_class_id = next(
    int(class_id) for class_id, name in object_names.items() if name == "person"
)
object_ids = [int(class_id) for class_id in sorted(object_names) if class_id != person_class_id]
object_column = {class_id: index for index, class_id in enumerate(object_ids)}
object_count = len(object_ids)
feature_names = [f"{object_names[class_id]}_presence" for class_id in object_ids]
feature_names += [f"{object_names[class_id]}_hand_proximity" for class_id in object_ids]

feature_path = OUTPUT_DIR / "temporal_object_interaction_features.npy"
names_path = OUTPUT_DIR / "temporal_object_video_names.npy"
manifest_path = OUTPUT_DIR / "temporal_object_feature_names.json"
completion_path = OUTPUT_DIR / "feature_cache_complete.json"
expected_shape = (len(metadata), SAMPLED_FRAMES, object_count * 2)
if feature_path.is_file():
    features = np.load(feature_path, mmap_mode="r+")
    if features.shape != expected_shape or features.dtype != np.float32:
        raise ValueError(f"Existing partial cache has the wrong shape or dtype: {features.shape}")
    if names_path.is_file():
        existing_names = np.load(names_path, allow_pickle=True).astype(str)
        if not np.array_equal(existing_names, video_names):
            raise ValueError("Existing partial cache belongs to different metadata rows.")
    print("Resuming the existing partial YOLO26s cache.", flush=True)
else:
    features = np.lib.format.open_memmap(
        feature_path, mode="w+", dtype=np.float32, shape=expected_shape,
    )
    features[:] = 0.0

# Resume from rows that have at least one detection. Completely empty rows are
# retried, which is safe and also covers an interrupted run.
nonzero_rows = np.any(features != 0, axis=(1, 2))
video_indices = np.flatnonzero(usable & ~nonzero_rows)
if args.max_videos is not None:
    video_indices = video_indices[:args.max_videos]
print("Videos queued:", len(video_indices), flush=True)
np.save(names_path, video_names)
manifest_path.write_text(json.dumps(feature_names, indent=2), encoding="utf-8")
completion_path.unlink(missing_ok=True)

torch.set_num_threads(min(8, torch.get_num_threads()))
frame_buffer = []
key_buffer = []
completed_videos = 0
missing_videos = 0
completed_frames = 0


def process_batch():
    global completed_frames
    if not frame_buffer:
        return
    object_results = object_model.predict(
        frame_buffer, imgsz=DETECTION_SIZE, conf=OBJECT_CONFIDENCE,
        batch=INFERENCE_BATCH, verbose=False, device="cpu",
    )
    pose_results = pose_model.predict(
        frame_buffer, imgsz=DETECTION_SIZE, conf=POSE_CONFIDENCE,
        batch=INFERENCE_BATCH, verbose=False, device="cpu",
    )

    for (row_index, slot), object_result, pose_result in zip(
        key_buffer, object_results, pose_results
    ):
        target = features[row_index, slot]
        presence = target[:object_count]
        hand_proximity = target[object_count:]
        person_box = None
        person_width = person_height = 1.0
        wrists = []

        if pose_result.boxes is not None and len(pose_result.boxes) > 0:
            pose_confidences = pose_result.boxes.conf.cpu().numpy()
            person_index = int(np.argmax(pose_confidences))
            person_box = pose_result.boxes.xyxy[person_index].cpu().numpy()
            person_width = max(float(person_box[2] - person_box[0]), 1.0)
            person_height = max(float(person_box[3] - person_box[1]), 1.0)
            if pose_result.keypoints is not None:
                wrist_xy = pose_result.keypoints.xy[person_index].cpu().numpy()
                wrist_conf = pose_result.keypoints.conf
                wrist_conf = (
                    wrist_conf[person_index].cpu().numpy()
                    if wrist_conf is not None
                    else np.ones(len(wrist_xy), dtype=np.float32)
                )
                for wrist_index in (9, 10):
                    if wrist_index < len(wrist_xy) and wrist_conf[wrist_index] >= MIN_KEYPOINT_CONFIDENCE:
                        wrists.append(wrist_xy[wrist_index])

        boxes = object_result.boxes
        if boxes is None or len(boxes) == 0:
            continue
        classes = boxes.cls.cpu().numpy().astype(int)
        confidences = boxes.conf.cpu().numpy()
        coordinates = boxes.xyxy.cpu().numpy()
        for class_id, confidence, box in zip(classes, confidences, coordinates):
            if class_id == person_class_id or class_id not in object_column:
                continue
            column = object_column[class_id]
            presence[column] = max(presence[column], float(confidence))
            center = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2], dtype=np.float32)
            if wrists:
                anchors = wrists
            elif person_box is not None:
                anchors = [np.array([
                    (person_box[0] + person_box[2]) / 2,
                    (person_box[1] + person_box[3]) / 2,
                ], dtype=np.float32)]
            else:
                anchors = []
            if anchors:
                distances = [
                    np.sqrt(((center[0] - anchor[0]) / person_width) ** 2
                            + ((center[1] - anchor[1]) / person_height) ** 2)
                    for anchor in anchors
                ]
                score = float(confidence) * float(np.exp(-0.5 * min(distances) ** 2))
                hand_proximity[column] = max(hand_proximity[column], score)

    completed_frames += len(frame_buffer)
    frame_buffer.clear()
    key_buffer.clear()


for row_index in video_indices:
    video_path = VIDEO_DIR / video_names[row_index]
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        capture.release()
        missing_videos += 1
        completed_videos += 1
        continue
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_indices = np.linspace(0, max(frame_count - 1, 0), SAMPLED_FRAMES, dtype=int)
    for slot, frame_index in enumerate(frame_indices):
        capture.set(cv2.CAP_PROP_POS_FRAMES, int(frame_index))
        ok, frame = capture.read()
        if ok:
            frame_buffer.append(frame)
            key_buffer.append((row_index, slot))
        if len(frame_buffer) >= INFERENCE_BATCH:
            process_batch()
    capture.release()
    completed_videos += 1
    if completed_videos % 250 == 0:
        features.flush()
        print(f"Videos {completed_videos}/{len(video_indices)}; frames inferred {completed_frames}", flush=True)

process_batch()
features.flush()
np.save(names_path, video_names)
manifest_path.write_text(json.dumps(feature_names, indent=2), encoding="utf-8")
completion_path.write_text(json.dumps({
    "complete": True,
    "videos_in_metadata": int(len(metadata)),
    "usable_videos": int(usable.sum()),
    "feature_shape": list(features.shape),
    "detector": "YOLO26s",
    "pose_detector": "YOLO11n-pose",
    "sampled_frames_per_video": SAMPLED_FRAMES,
}, indent=2), encoding="utf-8")
print("Videos processed this pass:", completed_videos)
print("Frames inferred:", completed_frames)
print("Videos unreadable:", missing_videos)
print("Feature shape:", features.shape)
print("Saved YOLO26s feature cache to:", feature_path)
