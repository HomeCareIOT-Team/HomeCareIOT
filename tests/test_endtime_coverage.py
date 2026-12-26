import unittest
from experiments.recordable.endtime_coverage import label_at

class EndTimeLabels(unittest.TestCase):
    def test_ignore_wins_at_boundary(self):
        self.assertEqual(label_at(1.5, [(1, 2)], [(2, 3)], .5), 'ignored')
        self.assertEqual(label_at(2, [(1, 2)], [(2, 3)], 1), 'ignored')

    def test_fall_end_is_retained(self):
        self.assertEqual(label_at(2, [(1, 2)], [(2, 3)], .5), 'positive')
        self.assertEqual(label_at(2.001, [(1, 2)], [(2, 3)], .5), 'fallen')
        self.assertEqual(label_at(3, [(1, 2)], [(2, 3)], .5), 'fallen')

    def test_short_fall_larger_band(self):
        self.assertEqual(label_at(1.8, [(1, 1.9)], [(1.9, 3)], .5), 'positive')
        self.assertEqual(label_at(1.8, [(1, 1.9)], [(1.9, 3)], 1), 'ignored')
        self.assertEqual(label_at(2.5, [(1, 1.9)], [(1.9, 3)], 1), 'fallen')

    def test_other_times_are_negative(self):
        self.assertEqual(label_at(.1, [(1, 2)], [(2, 3)], .5), 'negative')
        self.assertEqual(label_at(3.1, [(1, 2)], [(2, 3)], .5), 'negative')

if __name__ == '__main__':
    unittest.main()
