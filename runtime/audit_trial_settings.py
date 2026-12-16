"""Verify fixed DDS settings through reused result provenance and full quality grids."""
from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
import subprocess
import yaml
from finalize_comparison import expected_clips, sha

root = Path(__file__).resolve().parent
EXPECTED_DDS = {'mode': 'emulation', 'low_resolution': .8, 'high_resolution': .8,
                'low_qp': 36, 'high_qp': 26, 'batch_size': 15, 'rpn_enlarge_ratio': 0.,
                'prune_score': .5, 'objfilter_iou': .3, 'size_obj': .01, 'enforce_iframes': True}


def config_for(trial, record):
    file = root / 'results' / trial / 'workspace/configuration.yml'
    if sha(file) != record['configuration_sha256']:
        raise RuntimeError('Configuration bytes changed: ' + trial)
    return yaml.safe_load(file.read_text())


def execution_files(trial, record):
    folder = root / 'results' / trial
    adapted = {}
    if record.get('task_adapter_sha256'):
        manifest_file = folder / 'task_adapter.json'
        if sha(manifest_file) != record['task_adapter_sha256']:
            raise RuntimeError('Recorded task adapter changed: ' + trial)
        manifest = json.loads(manifest_file.read_text())
        if manifest['target_label'] != record.get('target_label', 'vehicle'):
            raise RuntimeError('Adapter target differs from the run record')
        for item in manifest['files']:
            if sha(root / 'upstream' / item['source']) != item['source_sha256']:
                raise RuntimeError('Adapter original author source changed')
            if sha(folder / item['source']) != item['adapted_sha256']:
                raise RuntimeError('Adapted execution file changed: ' + item['source'])
            adapted[item['source']] = item['adapted_sha256']
    for name in ['backend/__init__.py', 'backend/object_detector.py', 'backend/server.py',
                 'frontend/__init__.py', 'frontend/client.py', 'dds_utils.py', 'play_video.py',
                 'workspace/entrance.py', 'workspace/examine.py']:
        if name not in adapted and sha(folder / name) != sha(root / 'upstream' / name):
            raise RuntimeError('Unadapted author execution file differs: ' + name)
    model = root / 'models/faster_rcnn_resnet101_coco_2018_01_28/frozen_inference_graph.pb'
    if (folder / 'workspace/frozen_inference_graph.pb').resolve() != model.resolve():
        raise RuntimeError('Execution model binding differs from the fixed model')
    if sha(folder / 'protocol.log') != record['protocol_log_sha256']:
        raise RuntimeError('Original protocol execution log changed')
    if sha(root / 'bin/ffmpeg') != record['ffmpeg_adapter_sha256']:
        raise RuntimeError('FFmpeg compatibility adapter differs from the recorded run')


def protocol_source(trial, record):
    chain = []
    visited = set()
    while True:
        if trial in visited:
            raise RuntimeError('Cyclic reuse provenance')
        visited.add(trial)
        execution_files(trial, record)
        config = config_for(trial, record)
        chain.append(trial)
        dds_instances = [instance for instance in config['instances'] if instance['method'] == 'dds']
        if dds_instances:
            if len(dds_instances) != 1:
                raise RuntimeError('Ambiguous fixed DDS configuration')
            effective = {**config['default'], **dds_instances[0]}
            for name, expected in EXPECTED_DDS.items():
                if effective.get(name) != expected:
                    raise RuntimeError('%s differs in %s: %r != %r' % (trial, name, effective.get(name), expected))
            gt_instances = [instance for instance in config['instances'] if instance['method'] == 'gt']
            if len(gt_instances) != 1:
                raise RuntimeError('One original-quality reference is required')
            gt = {**config['default'], **gt_instances[0]}
            if gt['low_resolution'] != 1.0 or gt['low_qp'] != 24:
                raise RuntimeError('GT encoding/normalization differs from fixed clean configuration')
            return {'protocol_trial': trial, 'reuse_chain': chain,
                    'fixed_DDS': {name: effective[name] for name in EXPECTED_DDS},
                    'GT_resolution': gt['low_resolution'], 'GT_qp': gt['low_qp']}
        reuse = record.get('reused_from')
        if not reuse:
            raise RuntimeError('No DDS configuration or recorded source: ' + trial)
        source_file = root / 'results' / reuse['trial'] / 'run_record.json'
        if sha(source_file) != reuse['run_record_sha256']:
            raise RuntimeError('Reused source record changed: ' + trial)
        source = json.loads(source_file.read_text())
        if source['status'] != 'validated':
            raise RuntimeError('Cached DDS source was not validated')
        for key in ['frames', 'model_sha256', 'upstream_commit', 'requirements_lock_sha256', 'precision_environment']:
            if source[key] != record[key]:
                raise RuntimeError('Cache context differs: ' + key)
        if source.get('target_label', 'vehicle') != record.get('target_label', 'vehicle') or source.get('task_adapter_sha256') != record.get('task_adapter_sha256'):
            raise RuntimeError('Cached target class or task adapter differs')
        old_frames = json.loads((source_file.parent / 'trial_manifest.json').read_text())['frames']
        new_frames = json.loads((root / 'results' / trial / 'trial_manifest.json').read_text())['frames']
        if old_frames != new_frames:
            raise RuntimeError('Cached source uses different sampled frames')
        original_dds = next(item for item in source['measurements'] if '_dds_' in item['method'])
        reused_dds = next(item for item in record['measurements'] if '_dds_' in item['method'])
        if original_dds != reused_dds:
            raise RuntimeError('Cached DDS measurements differ from their protocol source')
        trial, record = reuse['trial'], source


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--require-complete', action='store_true')
    args = parser.parse_args()
    if subprocess.check_output(['git', '-C', str(root / 'upstream'), 'diff', 'HEAD', '--'], text=True):
        raise RuntimeError('Current tracked author source changed')
    checked, pending = [], []
    for clip in expected_clips():
        file = root / 'results' / clip['profile'] / 'run_record.json'
        record = json.loads(file.read_text()) if file.exists() else {}
        if record.get('status') != 'validated':
            pending.append(clip['profile'])
            continue
        config = config_for(clip['profile'], record)
        instances = config['instances']
        if len(instances) != 1 or instances[0]['method'] != 'mpeg':
            raise RuntimeError('Expected the full quality grid in profiling configuration')
        grid = instances[0]
        if sorted(grid['low_resolution']) != [.5, .7, .8] or sorted(grid['low_qp']) != [26, 28, 30, 32, 34, 36, 38, 40]:
            raise RuntimeError('The fixed 24-configuration grid changed')
        checked.append({'profile_trial': clip['profile'], 'configuration_sha256': record['configuration_sha256'],
                        'profile_run_record_sha256': sha(file), **protocol_source(clip['profile'], record)})
    result = {'status': 'validated_complete' if len(checked) == 29 and not pending else 'incomplete',
              'checked_utc': datetime.now(timezone.utc).isoformat(), 'expected_profiles': 29,
              'checked_profiles': len(checked), 'pending': pending, 'rows': checked,
              'scope': 'Fixed parameters, configurations, cache provenance, execution code/task adapters, model binding and log hashes; complements actual input/output and metric audits',
              'generator_sha256': sha(Path(__file__))}
    (root / 'trial_settings_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(len(checked), '/29 profile settings and cached DDS provenance verified;', len(pending), 'pending')
    if args.require_complete and result['status'] != 'validated_complete':
        raise SystemExit('All 29 settings/provenance checks are required for final acceptance')
