"""Synthetic selection cases; numbers here are fixtures, not paper measurements."""
import unittest
from finalize_static_comparison import select_static, comparison_rows


def point(name, size, f1):
    return {'method': name, 'total_bytes': size, 'F1': f1, 'resolution': .8, 'qp': 26}


class StaticSelection(unittest.TestCase):
    def test_rounded_f1_is_not_enough_to_reach_target(self):
        cheap = point('cheap', 100, .9007633588)
        sufficient = point('sufficient', 200, .9035831747)
        self.assertEqual(select_static([cheap, sufficient], .9014084507), sufficient)

    def test_unattained_target_is_missing(self):
        self.assertIsNone(select_static([point('one', 100, .8)], .9))

    def test_undefined_target_or_prediction_not_perfect(self):
        self.assertIsNone(select_static([point('one', 100, 1.)], None))
        self.assertIsNone(select_static([point('undefined', 100, None)], .5))

    def test_equal_cost_tie_prefers_higher_actual_f1(self):
        low, high = point('low', 100, .6), point('high', 100, .8)
        self.assertEqual(select_static([low, high], .5), high)

    def test_negative_saving_is_retained_and_all_points_remain(self):
        profile = {'genre': 'Traffic', 'sequence': 'synthetic', 'frames': 2,
                   'GT_bytes': 1000, 'eligible_GT_boxes': 1, 'profile_record_sha256': 'fixture',
                   'DDS_bytes': 200, 'DDS_F1': .5, 'static_configurations': [point('a', 100, .6), point('b', 300, .8)]}
        rows, points = comparison_rows([profile])
        self.assertEqual(rows[0]['byte_saving_at_DDS_target'], -1)
        self.assertEqual(len(points), 2)
        self.assertEqual(rows[0]['static_method'], 'a')

    def test_zero_target_is_valid_and_explicitly_flagged(self):
        profile = {'genre': 'Traffic', 'sequence': 'synthetic', 'frames': 2,
                   'GT_bytes': 1000, 'eligible_GT_boxes': 1, 'profile_record_sha256': 'fixture',
                   'DDS_bytes': 200, 'DDS_F1': 0., 'static_configurations': [point('a', 100, 0.)]}
        rows, _ = comparison_rows([profile])
        self.assertEqual(rows[0]['target_status'], 'matched')
        self.assertTrue(rows[0]['zero_F1_target'])


if __name__ == '__main__':
    unittest.main()
