"""Check that native receiver selection produces complete, size-exact shared metrics."""
import unittest
from run_awstream_replay import measure


class ReceiverMeasurement(unittest.TestCase):
    def setUp(self):
        self.inputs = {'frames': 17, 'segment_count': 2, 'segment_intervals': [[0, 15], [15, 17]],
                       'frontier': [
                           {'method': 'low', 'configuration': {}, 'segment_bytes': [100, 40],
                            'segment_counts': [[1, 2, 3], [0, 4, 5]]},
                           {'method': 'high', 'configuration': {}, 'segment_bytes': [200, 80],
                            'segment_counts': [[10, 0, 0], [2, 0, 1]]}]}
        self.events = [{'segment_id': 1, 'level': 0, 'payload_bytes': 100, 'wire_bytes': 120},
                       {'segment_id': 2, 'level': 1, 'payload_bytes': 80, 'wire_bytes': 100}]

    def test_selection_counts_are_aggregated_before_f1(self):
        result = measure(self.events, self.inputs)
        self.assertEqual((result['TP'], result['FP'], result['FN']), (3, 2, 4))
        self.assertEqual(result['F1'], .5)
        self.assertEqual((result['media_bytes'], result['data_wire_bytes'], result['frames']), (180, 220, 17))

    def test_missing_or_duplicate_segments_rejected(self):
        for events in [self.events[:1], [self.events[0], self.events[0]]]:
            with self.assertRaises(RuntimeError):
                measure(events, self.inputs)

    def test_wrong_payload_rejected(self):
        self.events[1]['payload_bytes'] = 79
        with self.assertRaises(RuntimeError):
            measure(self.events, self.inputs)

    def test_unknown_level_rejected(self):
        self.events[1]['level'] = 2
        with self.assertRaises(RuntimeError):
            measure(self.events, self.inputs)

    def test_empty_accuracy_remains_undefined(self):
        for item in self.inputs['frontier']:
            item['segment_counts'] = [[0, 0, 0], [0, 0, 0]]
        self.assertIsNone(measure(self.events, self.inputs)['F1'])


if __name__ == '__main__':
    unittest.main()
