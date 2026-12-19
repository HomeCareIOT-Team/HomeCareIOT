"""Export the trusted project forest to a portable NumPy inference artifact."""

import argparse
from pathlib import Path

import joblib
import numpy as np

from window_fall import FEATURE_NAMES, PortableForest


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=root / "fall_detection_output/fall_random_forest.joblib")
    parser.add_argument("--output", type=Path, default=root / "fall_detection_output/fall_random_forest_live.npz")
    args = parser.parse_args()
    model = joblib.load(args.input)
    if list(model.classes_) != [0, 1] or model.n_features_in_ != len(FEATURE_NAMES):
        raise ValueError("Expected the project's binary 10-feature forest")
    data = np.load(root / "fall_detection_output/fall_training_data.npz", allow_pickle=False)["features"]
    export_model(model, args.output, FEATURE_NAMES, data)


def export_model(model, output, names, data, **metadata):
    roots, left, right, features, thresholds, probabilities = [], [], [], [], [], []
    offset = 0
    for estimator in model.estimators_:
        tree = estimator.tree_
        roots.append(offset)
        left.extend(np.where(tree.children_left < 0, -1, tree.children_left + offset))
        right.extend(np.where(tree.children_right < 0, -1, tree.children_right + offset))
        features.extend(tree.feature)
        thresholds.extend(tree.threshold)
        counts = tree.value[:, 0, :]
        probabilities.extend(counts[:, 1] / counts.sum(axis=1))
        offset += tree.node_count
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output, roots=np.asarray(roots, dtype=np.int32),
                        left=np.asarray(left, dtype=np.int32), right=np.asarray(right, dtype=np.int32),
                        feature=np.asarray(features, dtype=np.int32), threshold=np.asarray(thresholds),
                        probability=np.asarray(probabilities), classes=np.asarray(model.classes_),
                        feature_names=np.asarray(names), **metadata)
    portable = PortableForest(output,names)
    rng = np.random.default_rng(42)
    probes = np.vstack([data, data[rng.integers(0, len(data), 200)] + rng.normal(0, 0.01, (200, len(names)))])
    error = np.max(np.abs(model.predict_proba(probes) - portable.predict_proba(probes)))
    if error > 1e-12:
        raise RuntimeError(f"Portable forest mismatch: {error}")
    print(f"Saved {output}; verified {len(probes)} rows, max error {error:.3g}")


if __name__ == "__main__":
    main()
