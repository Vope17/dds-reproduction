"""Meaningful edge cases for the scientific task/metric adapter; no model mocks."""
import ast
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from task_adapter import materialize_person_task, materialize_task

ROOT = Path(__file__).resolve().parent

def functions(path, names, constants=None):
    nodes = [node for node in ast.parse(path.read_text()).body
             if isinstance(node, ast.FunctionDef) and node.name in names]
    namespace = dict(constants or {})
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), namespace)
    return namespace

class PersonTaskMetrics(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.trial = Path(self.temporary.name)
        self.workspace = self.trial / 'workspace'
        self.workspace.mkdir()
        self.manifest = materialize_person_task(ROOT, self.trial, self.workspace)
        self.cli = functions(self.workspace / 'examine.py', ['parse', 'filter', 'iou', 'eval'],
                             {'relevant_classes': 'persons', 'iou_thresh': .3})
        self.inline = functions(self.trial / 'dds_utils.py', ['filter_results', 'iou', 'evaluate'])
        self.box = (.1, .1, .1, .1, 'persons', .9)

    def evaluate(self, predictions, reference):
        return self.cli['eval'](0, {0: predictions}, {0: reference}, .3, .5, .04, .04)

    def test_normal_counts_preserve_author_metric(self):
        original = functions(ROOT / 'upstream/workspace/examine.py', ['filter', 'iou', 'eval'],
                             {'relevant_classes': 'vehicle', 'iou_thresh': .3})
        vehicle = self.box[:4] + ('vehicle', .9)
        expected = original['eval'](0, {0: [vehicle]}, {0: [vehicle]}, .3, .5, .04, .04)
        self.assertEqual(self.evaluate([self.box], [self.box]), expected)

    def test_empty_prediction_with_reference_has_zero_F1(self):
        result = self.evaluate([], [self.box])
        self.assertEqual(result[:3], (0, 0, 1))
        self.assertEqual(result[-1], 0.0)

    def test_false_positive_without_reference_has_zero_F1(self):
        result = self.evaluate([self.box], [])
        self.assertEqual(result[:3], (0, 1, 0))
        self.assertEqual(result[-1], 0.0)

    def test_both_empty_is_undefined_not_perfect_accuracy(self):
        self.assertIsNone(self.evaluate([], [])[-1])

    def test_inline_metric_handles_empty_cases_as_well(self):
        region = SimpleNamespace(x=.1, y=.1, w=.1, h=.1, label='persons', conf=.9)
        self.assertEqual(self.inline['evaluate'](0, {0: []}, {0: [region]}, .3, .5, .04, .04)[-1], 0.0)
        self.assertIsNone(self.inline['evaluate'](0, {0: []}, {0: []}, .3, .5, .04, .04)[-1])

    def test_entrypoint_and_target_are_materialized(self):
        self.assertFalse((self.trial / 'play_video.py').is_symlink())
        self.assertIn('single_result.label == "persons"', (self.trial / 'backend/server.py').read_text())
        self.assertEqual(self.manifest['coco_ids'], [1, 2, 4])

    def test_vehicle_guard_retains_label_and_handles_empty(self):
        materialize_task(ROOT, self.trial, self.workspace, 'vehicle')
        evaluator = functions(self.workspace / 'examine.py', ['filter', 'iou', 'eval'],
                              {'relevant_classes': 'vehicle', 'iou_thresh': .3})
        vehicle = self.box[:4] + ('vehicle', .9)
        self.assertEqual(evaluator['eval'](0, {0: [vehicle]}, {0: [vehicle]}, .3, .5, .04, .04)[-1], 1.0)
        self.assertIsNone(evaluator['eval'](0, {0: []}, {0: []}, .3, .5, .04, .04)[-1])

if __name__ == '__main__':
    unittest.main()
