"""Catch real source-ID naming failures without starting inference or creating a trial."""
from pathlib import Path
import json
import subprocess
import unittest
from runtime_identifiers import valid_identifier

root = Path(__file__).resolve().parent


class TrialIdentifierIntegration(unittest.TestCase):
    def test_hyphenated_author_id_reaches_frame_validation(self):
        command = [str(root / '.venv-tf210/bin/python'), str(root / 'run_recorded_trial.py'),
                   '--trial', 'tf210_dashcam_Cw0d-nqSNE8_600', '--frames', '0']
        result = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('frames must be positive', result.stderr)

    def test_every_frozen_dashcam_trial_and_report_name_is_valid(self):
        catalog = json.loads((root / 'derived_dashcam_manifest.json').read_text())
        self.assertEqual(len(catalog['datasets']), 9)
        for dataset in catalog['datasets']:
            for name in [dataset['protocol_trial'], dataset['profile_trial'],
                         'dashcam_quality_' + dataset['sequence_id']]:
                self.assertTrue(valid_identifier(name), name)

    def test_path_and_shell_characters_remain_rejected(self):
        for name in ['', '../trial', '/tmp/trial', 'a/b', 'a.b', 'a b', 'a;touch', 'a$(x)', 'a\\b']:
            self.assertFalse(valid_identifier(name), name)


if __name__ == '__main__':
    unittest.main()
