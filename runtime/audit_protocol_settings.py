"""Audit all 29 original GT/MPEG/DDS runs independently of pending quality scans."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

from audit_trial_settings import protocol_source
from finalize_comparison import COMMIT, MODEL, expected_clips, sha

root = Path(__file__).resolve().parent


def protocol_names():
    names = {}
    for catalog, prefix in [('derived_cdnet_manifest.json', 'tf210_cdnet'),
                            ('derived_visdrone_manifest.json', 'tf210_drone'),
                            ('derived_dashcam_manifest.json', 'tf210_dashcam')]:
        for dataset in json.loads((root / catalog).read_text())['datasets']:
            profile = dataset.get('profile_trial') or prefix + '_profile_' + dataset['sequence_id']
            names[profile] = dataset.get('protocol_trial') or prefix + '_' + dataset['sequence_id']
    for profile in ['tf210_quality_profile306', 'tf210_quality_profile_trafficcam2_60']:
        record = json.loads((root / 'results' / profile / 'run_record.json').read_text())
        source = record['reused_from']
        if sha(root / 'results' / source['trial'] / 'run_record.json') != source['run_record_sha256']:
            raise RuntimeError('Canonical protocol differs from the archived profile reference')
        names[profile] = source['trial']
    return names


def main():
    started_utc = datetime.now(timezone.utc).isoformat()
    if sha(root / 'models/faster_rcnn_resnet101_coco_2018_01_28/frozen_inference_graph.pb') != MODEL:
        raise RuntimeError('Actual fixed pretrained model changed')
    if subprocess.check_output(['git', '-C', str(root / 'upstream'), 'diff', 'HEAD', '--'], text=True):
        raise RuntimeError('Author tracked source changed')
    names = protocol_names()
    rows = []
    for clip in expected_clips():
        trial = names[clip['profile']]
        folder = root / 'results' / trial
        file = folder / 'run_record.json'
        record = json.loads(file.read_text())
        target = 'persons' if clip['genre'] == 'Drone' else 'vehicle'
        if record['status'] != 'validated' or not record.get('ended_utc'):
            raise RuntimeError('Basic protocol has not finished: ' + trial)
        if record['model_sha256'] != MODEL or record['upstream_commit'] != COMMIT or record['upstream_tracked_diff']:
            raise RuntimeError('Basic protocol model or author source differs')
        if record['frames'] != clip['frames'] or record.get('source_video', 'trafficcam_1') != clip['source_video']:
            raise RuntimeError('Basic protocol refers to different sampled data')
        if record.get('target_label', 'vehicle') != target or record['precision_environment']['NVIDIA_TF32_OVERRIDE'] != '0':
            raise RuntimeError('Basic protocol target or precision differs')
        if record['requirements_lock_sha256'] != sha(root / 'requirements-tf210.lock'):
            raise RuntimeError('Basic protocol dependency lock differs')
        if record['gpu_devices_created'] != 4 or len(record['measurements']) != 4:
            raise RuntimeError('Four complete GPU protocol methods are required')
        if sha(folder / 'trial_manifest.json') != record['data_manifest_sha256']:
            raise RuntimeError('Basic protocol frame manifest changed')
        for measurement in record['measurements']:
            if measurement['frame_count'] != clip['frames'] or sha(folder / 'workspace/results' / measurement['method']) != measurement['output_sha256']:
                raise RuntimeError('Basic protocol output hash or frame coverage changed')
        rows.append({'genre': clip['genre'], 'sequence': clip['sequence'], 'frames': clip['frames'],
                     'target_label': target, 'run_record_sha256': sha(file),
                     'model_sha256': record['model_sha256'], **protocol_source(trial, record)})
    counts = {genre: sum(row['genre'] == genre for row in rows) for genre in ['Traffic', 'Dashcam', 'Drone']}
    if counts != {'Traffic': 7, 'Dashcam': 9, 'Drone': 13}:
        raise RuntimeError('The fixed 7/9/13 basic protocol scope is incomplete')
    result = {'status': 'validated_all_29_basic_protocol_settings',
              'started_utc': started_utc, 'checked_utc': datetime.now(timezone.utc).isoformat(),
              'command': [sys.executable, *sys.argv], 'python_version': sys.version,
              'counts': counts, 'rows': rows,
              'generator_sha256': sha(Path(__file__)), 'settings_helper_sha256': sha(root / 'audit_trial_settings.py'),
              'scope': 'All basic protocol settings, model, execution code/logs and four-method output hashes; independent of pending quality scans. Not a complete main comparison or a final input-frame rehash.'}
    (root / 'protocol_settings_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print('All 29 basic protocol settings and execution records verified:', counts)


if __name__ == '__main__':
    main()
