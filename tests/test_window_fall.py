import unittest
from types import SimpleNamespace

import numpy as np

from live_fall import PoseSample
from window_fall import RollingForest, window_features


class ConstantForest:
    n_features_in_ = 10
    classes_ = np.array([0, 1])

    def predict_proba(self, x):
        return np.array([[0.1, 0.9]])


def sample(t, tilt=10, hip=0.4, aspect=0.5):
    return PoseSample(t, hip, 0.6, aspect, tilt, pose_conf=0.8)


class WindowTests(unittest.TestCase):
    def test_feature_order_and_transition(self):
        x = window_features([sample(0), sample(1, 80, 0.6, 1.3)])
        np.testing.assert_allclose(x[[0, 2, 4, 6, 7, 8, 9]], [1.3, 80, 0.6, 0.2, 0.5, 1, 0.8], atol=1e-6)

    def test_static_high_score_does_not_alert(self):
        f = RollingForest(ConstantForest())
        self.assertFalse(any(f.update(1, sample(i * 0.4, 80, 0.7, 1.4))[1] for i in range(12)))

    def test_motion_requires_repeated_scores_and_latches(self):
        f = RollingForest(ConstantForest())
        events = []
        for i in range(12):
            s = sample(i * 0.4) if i < 4 else sample(i * 0.4, 80, 0.7, 1.4)
            events.append(f.update(1, s)[1])
        self.assertEqual(sum(events), 1)
        self.assertTrue(f.alert_visible(1, 4.4))

    def test_reset_and_reconnect(self):
        f = RollingForest(ConstantForest())
        f.update(1, sample(0))
        f.reconnect(1, 2)
        self.assertIn(2, f.tracks)
        f.update(2, sample(3))
        self.assertEqual(len(f.tracks[2].samples), 1)


if __name__ == "__main__":
    unittest.main()
