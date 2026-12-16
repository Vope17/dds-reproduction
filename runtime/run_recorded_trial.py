"""Run unchanged upstream GT/MPEG/DDS and retain a verifiable experiment record."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
import yaml
from runtime_identifiers import valid_identifier

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--trial', required=True)
parser.add_argument('--frames', type=int, required=True)
parser.add_argument('--source-video', default='trafficcam_1')
parser.add_argument('--data-root', type=Path, help='Explicit root for a validated original-source re-extraction')
parser.add_argument('--profile-from', help='Validated trial whose GT, DDS and MPEG results can be reused')
parser.add_argument('--timeout-seconds', type=int, default=1800)
parser.add_argument('--target-label', choices=['vehicle', 'persons'], default='vehicle')
parser.add_argument('--guard-empty-metrics', action='store_true')
args = parser.parse_args()
if not valid_identifier(args.trial):
    parser.error('trial must contain only ASCII letters, numbers, underscores and hyphens')
if args.frames < 1:
    parser.error('frames must be positive; preparation checks the available source sequence')
if args.timeout_seconds < 1:
    parser.error('timeout must be positive')
trial = root / 'results' / args.trial
if (trial / 'run_record.json').exists():
    parser.error('This recorded trial already exists; use a new name to retain its evidence')
trial.mkdir(parents=True, exist_ok=True)
workspace = trial / 'workspace'
record_file = trial / 'run_record.json'

def now():
    return datetime.now(timezone.utc).isoformat()

def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() if hasattr(hashlib, 'file_digest') else hashlib.sha256(stream.read()).hexdigest()

record = {
    'started_utc': now(), 'status': 'running', 'trial': args.trial,
    'frames': args.frames, 'source_video': args.source_video, 'argv': sys.argv, 'python': sys.version,
    'target_label': args.target_label,
    'guard_empty_metrics': args.guard_empty_metrics or args.target_label == 'persons',
    'target_coco_ids': [1, 2, 4] if args.target_label == 'persons' else [3, 6, 7, 8],
    'python_executable': sys.executable, 'platform': platform.platform(),
    'tensorflow': importlib.metadata.version('tensorflow'),
    'runtime_library_manifest': json.loads((root / 'bootstrap_tf210.json').read_text()),
    'precision_environment': {k: os.environ.get(k) for k in
        ['NVIDIA_TF32_OVERRIDE', 'TF_ENABLE_ONEDNN_OPTS', 'CUDA_VISIBLE_DEVICES']},
    'requirements_lock_sha256': sha256(root / 'requirements-tf210.lock'),
    'model_sha256': sha256(root / 'models/faster_rcnn_resnet101_coco_2018_01_28/frozen_inference_graph.pb'),
    'upstream_commit': subprocess.check_output(['git', '-C', str(root / 'upstream'), 'rev-parse', 'HEAD'], text=True).strip(),
    'upstream_tracked_diff': subprocess.check_output(['git', '-C', str(root / 'upstream'), 'diff', 'HEAD', '--'], text=True),
    'steps': [], 'scope': 'Author %s sample; not the full Figure 9 datasets' % args.source_video,
    'recorder_sha256': sha256(Path(__file__)),
    'preparation_script_sha256': sha256(root / 'prepare_cpu_trial.py'),
    'identifier_validator_sha256': sha256(root / 'runtime_identifiers.py'),
}

def save():
    record_file.write_text(json.dumps(record, indent=2) + '\n')

def run(command, cwd, log_name):
    step = {'command': command, 'cwd': str(cwd), 'log': log_name, 'started_utc': now()}
    record['steps'].append(step)
    save()
    with (trial / log_name).open('w') as log:
        result = subprocess.run(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
    step.update(ended_utc=now(), returncode=result.returncode)
    save()
    if result.returncode:
        raise RuntimeError('Command failed; inspect ' + log_name)

save()
try:
    if record['tensorflow'] != '2.10.1' or os.environ.get('NVIDIA_TF32_OVERRIDE') != '0':
        raise RuntimeError('Activate the verified TF2.10 FP32 environment first')
    if record['upstream_tracked_diff']:
        raise RuntimeError('Author tracked source changed; review before running')
    preparation = [sys.executable, str(root / 'prepare_cpu_trial.py'), '--trial', args.trial,
                   '--frames', str(args.frames), '--source-video', args.source_video,
                   '--target-label', args.target_label]
    if args.data_root:
        preparation.extend(['--data-root', str(args.data_root.resolve())])
        record['derived_data_root'] = str(args.data_root.resolve())
        record['source_provenance_sha256'] = sha256(args.data_root / args.source_video / 'source_manifest.json')
        record['scope'] = 'Derived source dataset; original/replacement provenance is recorded in trial_manifest.json; not canonical author PNGs or the full Figure 9'
    if args.guard_empty_metrics:
        preparation.append('--guard-empty-metrics')
    run(preparation, root, 'prepare.log')
    if (trial / 'task_adapter.json').exists():
        record['task_adapter_sha256'] = sha256(trial / 'task_adapter.json')
    expected_rows = 4
    expected_gpu_processes = 4
    if args.profile_from:
        if not valid_identifier(args.profile_from):
            raise ValueError('Invalid source trial name')
        source = root / 'results' / args.profile_from
        previous = json.loads((source / 'run_record.json').read_text())
        if previous['status'] != 'validated' or previous['frames'] != args.frames:
            raise RuntimeError('Profile reference must be a validated trial of the same frames')
        if previous.get('target_label', 'vehicle') != args.target_label:
            raise RuntimeError('Profile reference uses a different target class')
        if previous.get('task_adapter_sha256') != record.get('task_adapter_sha256'):
            raise RuntimeError('Profile task adapter differs from its reference')
        for key in ['model_sha256', 'upstream_commit', 'requirements_lock_sha256', 'precision_environment']:
            if previous[key] != record[key]:
                raise RuntimeError('Profile reference differs: ' + key)
        source_data = json.loads((source / 'trial_manifest.json').read_text())['frames']
        if source_data != json.loads((trial / 'trial_manifest.json').read_text())['frames']:
            raise RuntimeError('Profile reference data hashes differ')
        record['reused_from'] = {'trial': args.profile_from,
            'run_record_sha256': sha256(source / 'run_record.json'), 'outputs': []}
        for measurement in previous['measurements']:
            name = measurement['method']
            original = source / 'workspace/results' / name
            if sha256(original) != measurement['output_sha256']:
                raise RuntimeError('Reference output changed: ' + name)
            (workspace / 'results' / name).symlink_to(original)
            record['reused_from']['outputs'].append(measurement)
        (workspace / 'stats').write_bytes((source / 'workspace/stats').read_bytes())
        configuration = yaml.safe_load((workspace / 'configuration.yml').read_text())
        configuration['instances'] = [{'method': 'mpeg', 'low_resolution': [0.8, 0.7, 0.5],
            'low_qp': [26, 28, 30, 32, 34, 36, 38, 40]}]
        (workspace / 'configuration.yml').write_text(yaml.safe_dump(configuration))
        record['profile_scope'] = ('DDS paper section 5.1 resolution/QP grid in stable-network MPEG mode; '
            'configuration profile only, not the full AWStream runtime or a verified author selection policy')
        record['profile_grid'] = configuration['instances'][0]
        expected_rows = 26  # GT, DDS, 24 MPEG configurations
        expected_gpu_processes = 22  # Two validated MPEG configurations are reused
    record['configuration_sha256'] = sha256(workspace / 'configuration.yml')
    record['data_manifest_sha256'] = sha256(trial / 'trial_manifest.json')
    record['ffmpeg_adapter_sha256'] = sha256(root / 'bin/ffmpeg')
    record['ffmpeg_version'] = subprocess.check_output(['/usr/bin/ffmpeg', '-version'], text=True).splitlines()[0]
    run(['timeout', '%ds' % args.timeout_seconds, sys.executable, 'entrance.py'], workspace, 'protocol.log')
    video_name = '%s_first%d' % (args.source_video, args.frames)
    run([sys.executable, 'examine.py', video_name, 'results', 'stats'], workspace, 'evaluation.txt')
    rows = list(csv.DictReader((workspace / 'stats').open()))
    if len(rows) != expected_rows or len({row['video-name'] for row in rows}) != expected_rows:
        raise RuntimeError('Unexpected number of unique method stats')
    evaluations = {}
    for line in (trial / 'evaluation.txt').read_text().splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0].startswith(video_name):
            evaluations[fields[0]] = None if fields[-1] == 'None' else float(fields[-1])
    measurements = []
    for row in rows:
        name = Path(row['video-name']).name
        output = workspace / 'results' / name
        parsed = list(csv.reader(output.open()))
        frame_ids = sorted({int(line[0]) for line in parsed})
        if frame_ids != list(range(args.frames)) or int(row['frames']) != args.frames:
            raise RuntimeError('Incomplete frame coverage: ' + name)
        measurement = {'method': name, 'total_bytes': int(row['total-size']),
            'base_bytes': int(row['low-size']), 'second_phase_bytes': int(row['high-size']),
            'frame_count': len(frame_ids), 'first_frame': frame_ids[0], 'last_frame': frame_ids[-1],
            'output_sha256': sha256(output), 'result_rows': len(parsed)}
        if not name.endswith('_gt'):
            measurement['F1_from_author_examine'] = evaluations[name]
        measurements.append(measurement)
    protocol_log = (trial / 'protocol.log').read_text()
    if 'Traceback (most recent call last)' in protocol_log or 'CUDNN_STATUS_INTERNAL_ERROR' in protocol_log:
        raise RuntimeError('Author child process error in protocol log')
    record['gpu_devices_created'] = protocol_log.count('Created device /job:localhost/replica:0/task:0/device:GPU:0')
    if record['gpu_devices_created'] != expected_gpu_processes:
        raise RuntimeError('Expected all newly run author processes to initialize GPU')
    if record.get('task_adapter_sha256') and protocol_log.count('Server started (target=%s; source=' % args.target_label) != expected_gpu_processes:
        raise RuntimeError('Task adapter was not loaded by every new author process')
    dds = [m for m in measurements if '_dds_' in m['method']]
    if len(dds) != 1:
        raise RuntimeError('Expected one DDS result')
    record['dds_second_phase_used'] = dds[0]['second_phase_bytes'] > 0
    record['dds_requested_regions_in_new_log'] = sum(int(count) for count in re.findall(r'Sent (\d+) regions which have', protocol_log))
    if not record['dds_second_phase_used'] and record['dds_requested_regions_in_new_log'] > 0:
        raise RuntimeError('DDS requested regions but recorded no second-phase bytes')
    record.update(status='validated', measurements=measurements,
        evaluation='author examine.py: %s, IoU .3, GT conf .3, prediction conf .5, max area .04' % args.target_label,
        protocol_log_sha256=sha256(trial / 'protocol.log'),
        evaluation_sha256=sha256(trial / 'evaluation.txt'))
except Exception as error:
    record.update(status='failed', error=repr(error))
    raise
finally:
    record['ended_utc'] = now()
    save()
    print(record_file, flush=True)
