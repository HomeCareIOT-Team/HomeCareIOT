"""Rolling adapter for the 10-feature clip forest. Thresholds require validation."""

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

FEATURE_NAMES = (
    "max_box_aspect", "mean_box_aspect", "max_torso_angle", "mean_torso_angle",
    "max_hip_y", "mean_hip_y", "max_downward_step", "horizontal_fraction",
    "upright_to_horizontal", "mean_pose_confidence",
)


class PortableForest:
    """Inference-only representation of a binary sklearn random forest."""
    n_features_in_ = len(FEATURE_NAMES)

    def __init__(self, path, feature_names=FEATURE_NAMES):
        self.n_features_in_ = len(feature_names)
        with np.load(path, allow_pickle=False) as data:
            self.roots = data["roots"].copy()
            self.left = data["left"].copy()
            self.right = data["right"].copy()
            self.feature = data["feature"].copy()
            self.threshold = data["threshold"].copy()
            self.probability = data["probability"].copy()
            self.classes_ = data["classes"].copy()
            if tuple(data["feature_names"].tolist()) != tuple(feature_names):
                raise ValueError("Portable forest feature order does not match")

    def predict_proba(self, x):
        x = np.asarray(x, dtype=np.float32)
        if x.ndim != 2 or x.shape[1] != self.n_features_in_ or not np.isfinite(x).all():
            raise ValueError(f"Expected finite rows of {self.n_features_in_} features")
        results = []
        for row in x:
            nodes = self.roots.copy()
            while True:
                active = self.left[nodes] >= 0
                if not active.any():
                    break
                current = nodes[active]
                go_left = row[self.feature[current]] <= self.threshold[current]
                nodes[active] = np.where(go_left, self.left[current], self.right[current])
            p = float(self.probability[nodes].mean())
            results.append([1 - p, p])
        return np.asarray(results)


def window_features(samples):
    """Match the feature order and definitions in train_fall_model.py."""
    aspect = np.asarray([s.aspect for s in samples], dtype=float)
    angle = np.asarray([s.tilt for s in samples], dtype=float)
    hip = np.asarray([s.hip_y for s in samples], dtype=float)
    conf = np.asarray([s.pose_conf for s in samples], dtype=float)
    finite = np.isfinite(angle)
    horizontal = (finite & (angle > 52)) | (aspect > 1.08)
    upright = finite & (angle < 38) & (aspect < 0.95)
    transition = any(upright[i] and np.any(horizontal[i + 1:i + 5]) for i in range(len(hip)))
    drops = np.diff(hip)
    return np.asarray([
        aspect.max(), aspect.mean(), angle[finite].max() if finite.any() else 0,
        angle[finite].mean() if finite.any() else 0, hip.max(), hip.mean(),
        max(float(drops.max()) if len(drops) else 0, 0), horizontal.mean(),
        float(transition), conf.mean(),
    ], dtype=np.float32)


@dataclass
class WindowState:
    samples: deque = field(default_factory=deque)
    last_seen: float = -float("inf")
    positive_count: int = 0
    clear_since: float | None = None
    latched: bool = False
    motion_until: float = -float("inf")
    alert_until: float = -float("inf")


class RollingForest:
    def __init__(self, model, threshold=0.5, window_seconds=4.0):
        if not 0 < threshold <= 1 or window_seconds < 2:
            raise ValueError("Invalid threshold or window duration")
        if getattr(model, "n_features_in_", None) != len(FEATURE_NAMES):
            raise ValueError("Expected a trained 10-feature fall classifier")
        classes = list(model.classes_)
        if 1 not in classes:
            raise ValueError("Classifier must include FALL class 1")
        if hasattr(model, "n_jobs"):
            model.n_jobs = 1
        self.model = model
        self.fall_column = classes.index(1)
        self.threshold = threshold
        self.window_seconds = window_seconds
        self.tracks = {}
        self.scored_windows = 0
        self.max_score = None

    @classmethod
    def load(cls, path, **kwargs):
        if Path(path).suffix.lower() == ".npz":
            return cls(PortableForest(path), **kwargs)
        # Joblib files can execute code. Only load this project's trusted artifact.
        import joblib
        return cls(joblib.load(Path(path)), **kwargs)

    def reconnect(self, old_id, new_id):
        if old_id in self.tracks and new_id not in self.tracks:
            self.tracks[new_id] = self.tracks.pop(old_id)

    def alert_visible(self, track_id, now):
        state = self.tracks.get(track_id)
        return state is not None and now < state.alert_until

    def update(self, track_id, sample, temporal_candidate=False):
        t = sample.t
        for key in list(self.tracks):
            if t - self.tracks[key].last_seen > self.window_seconds + 2:
                del self.tracks[key]
        state = self.tracks.setdefault(track_id, WindowState())
        if t - state.last_seen > 1.2:
            state = self.tracks[track_id] = WindowState()
        state.last_seen = t
        state.samples.append(sample)
        while state.samples and t - state.samples[0].t > self.window_seconds:
            state.samples.popleft()
        if temporal_candidate:
            state.motion_until = t + 1.5
        if len(state.samples) < 5 or t - state.samples[0].t < 1.3:
            return None, False, "warming up"
        features = window_features(state.samples)
        score = float(self.model.predict_proba(features.reshape(1, -1))[0, self.fall_column])
        self.scored_windows += 1
        self.max_score = score if self.max_score is None else max(self.max_score, score)
        # Static lying alone must not trigger a fall alert. Motion evidence is
        # provisional and can be absent when a fall is occluded or begins seated.
        motion = (t <= state.motion_until or
                  (features[8] > 0 and (features[6] >= 0.025 or features[2] >= 65)))
        positive = score >= self.threshold and motion
        state.positive_count = state.positive_count + 1 if positive else 0
        if not positive:
            if state.clear_since is None:
                state.clear_since = t
            elif t - state.clear_since >= 2:
                state.latched = False
        else:
            state.clear_since = None
        alert = positive and state.positive_count >= 2 and not state.latched
        if alert:
            state.latched = True
            state.alert_until = t + 4
        return score, alert, "motion evidence" if motion else "no motion evidence"
