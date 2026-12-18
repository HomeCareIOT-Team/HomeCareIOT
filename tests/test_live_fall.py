import unittest

from live_fall import LiveFallMonitor, PoseSample, pose_sample


def standing(t, hip=0.46):
    return PoseSample(t, hip, 0.55, 0.42, 10)


def lying(t):
    return PoseSample(t, 0.70, 0.35, 1.4, 75)


class LiveFallTests(unittest.TestCase):
    def test_standing_to_low_alerts_once(self):
        monitor = LiveFallMonitor()
        self.assertFalse(monitor.update(1, standing(0), 0.8)[0])
        self.assertTrue(monitor.update(1, standing(0.3), 0.8)[0])
        self.assertFalse(monitor.update(1, lying(0.8), 0.4)[1])
        self.assertTrue(monitor.update(1, lying(1.1), 0.4)[1])
        self.assertTrue(monitor.alert_visible(1, 2))
        self.assertFalse(monitor.update(1, lying(1.5), 0.4)[1])

    def test_front_facing_collapse_can_use_height_change(self):
        monitor = LiveFallMonitor()
        monitor.update(1, standing(0), 0.8)
        monitor.update(1, standing(0.2), 0.8)
        low = lambda t: PoseSample(t, 0.66, 0.35, 0.85, 20)
        self.assertFalse(monitor.update(1, low(0.8), 0.5)[1])
        self.assertTrue(monitor.update(1, low(1.1), 0.5)[1])

    def test_strong_rotation_alerts_before_occlusion(self):
        monitor = LiveFallMonitor()
        monitor.update(1, standing(0), 0.8)
        monitor.update(1, standing(0.3), 0.8)
        self.assertTrue(monitor.update(1, lying(0.8), 0.7)[1])

    def test_rotation_without_descent_waits_for_more_evidence(self):
        monitor = LiveFallMonitor()
        monitor.update(1, standing(0, hip=0.85), 0.9)
        monitor.update(1, standing(0.3, hip=0.85), 0.9)
        rotated = PoseSample(0.8, 0.83, 0.34, 1.3, 80)
        self.assertFalse(monitor.update(1, rotated, 0.85)[1])

    def test_short_single_person_id_handoff_preserves_history(self):
        monitor = LiveFallMonitor()
        box = (0.2, 0.2, 0.5, 0.8)
        monitor.update(1, PoseSample(0, 0.5, 0.6, 0.5, 10, box), 0.9)
        monitor.update(1, PoseSample(0.3, 0.5, 0.6, 0.5, 10, box), 0.9)
        changed = PoseSample(0.7, 0.65, 0.35, 1.2, 80, (0.2, 0.4, 0.62, 0.75))
        self.assertEqual(monitor.reconnect(2, changed, 0.9, True), 1)
        self.assertTrue(monitor.update(2, changed, 0.9)[1])
        self.assertNotIn(1, monitor.tracks)

    def test_handoff_rejects_distant_or_multiple_people(self):
        monitor = LiveFallMonitor()
        box = (0.1, 0.1, 0.3, 0.7)
        monitor.update(1, PoseSample(0, 0.5, 0.6, 0.3, 10, box), 0.9)
        monitor.update(1, PoseSample(0.3, 0.5, 0.6, 0.3, 10, box), 0.9)
        far = PoseSample(0.7, 0.5, 0.6, 0.3, 10, (1.2, 0.1, 1.4, 0.7))
        nearby = PoseSample(0.7, 0.5, 0.6, 0.3, 10, box)
        self.assertIsNone(monitor.reconnect(2, far, 0.9, True))
        self.assertIsNone(monitor.reconnect(2, nearby, 0.9, False))
        self.assertIsNone(monitor.reconnect(2, nearby, 0.2, True))

    def test_handoff_across_occluded_fall(self):
        monitor = LiveFallMonitor()
        box = (0.1, 0.1, 0.3, 0.8)
        monitor.update(1, PoseSample(0, 0.48, 0.7, 0.29, 5, box), 0.9)
        monitor.update(1, PoseSample(0.3, 0.48, 0.7, 0.29, 5, box), 0.9)
        low = PoseSample(1.2, 0.70, 0.4, 1.38, 80, (0.45, 0.55, 1.00, 0.95))
        self.assertEqual(monitor.reconnect(3, low, 0.9, True), 1)
        self.assertTrue(monitor.update(3, low, 0.9)[1])

    def test_already_lying_and_slow_transition_do_not_alert(self):
        monitor = LiveFallMonitor()
        for t in (0, 0.3, 1, 2, 3):
            self.assertFalse(monitor.update(1, lying(t), 0.8)[1])
        monitor = LiveFallMonitor()
        monitor.update(1, standing(0), 0.8)
        monitor.update(1, standing(0.3), 0.8)
        self.assertFalse(monitor.update(1, lying(3), 0.8)[1])
        self.assertFalse(monitor.update(1, lying(3.3), 0.8)[1])

    def test_weak_or_single_detections_are_hidden(self):
        monitor = LiveFallMonitor()
        self.assertFalse(monitor.update(1, standing(0), 0.16)[0])
        self.assertFalse(monitor.update(1, standing(0.2), 0.8)[0])
        self.assertFalse(monitor.update(1, standing(0.4), 0.2)[0])
        self.assertTrue(monitor.update(1, standing(0.6), 0.8)[0])

    def test_tracks_are_independent_and_expire(self):
        monitor = LiveFallMonitor()
        monitor.update(1, standing(0), 0.8)
        monitor.update(1, standing(0.3), 0.8)
        self.assertFalse(monitor.update(2, lying(0.8), 0.8)[1])
        self.assertFalse(monitor.update(2, lying(1.1), 0.8)[1])
        monitor.prune(8)
        self.assertEqual(monitor.tracks, {})

    def test_alert_rearms_after_upright(self):
        monitor = LiveFallMonitor()
        for sample in (standing(0), standing(0.3), lying(0.8), lying(1.1)):
            monitor.update(1, sample, 0.8)
        alerts = []
        for sample in (standing(2), standing(2.6), lying(3), lying(3.3)):
            _, alert, _ = monitor.update(1, sample, 0.8)
            alerts.append(alert)
        self.assertEqual(sum(alerts), 1)

    def test_missing_torso_is_rejected(self):
        points = [[10, 10] for _ in range(17)]
        confidence = [0.8] * 17
        confidence[11] = confidence[12] = 0
        self.assertIsNone(pose_sample([0, 0, 50, 100], points, confidence, 480, 0))

    def test_valid_torso_geometry(self):
        points = [[10, 10] for _ in range(17)]
        points[5], points[6] = [20, 20], [40, 20]
        points[11], points[12] = [20, 60], [40, 60]
        sample = pose_sample([0, 0, 60, 100], points, [0.8] * 17, 200, 0)
        self.assertIsNotNone(sample)
        self.assertTrue(sample.upright)
        self.assertAlmostEqual(sample.hip_y, 0.3)


if __name__ == "__main__":
    unittest.main()
