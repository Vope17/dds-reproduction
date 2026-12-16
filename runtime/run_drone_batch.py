"""Run a fixed dataset catalog serially; defaults retain the original Drone command."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--include-profiles', action='store_true')
parser.add_argument('--catalog', default='derived_visdrone_manifest.json')
parser.add_argument('--prefix', default='tf210_drone')
parser.add_argument('--progress-file', default='drone_batch_progress.json')
parser.add_argument('--expected-count', type=int, default=13)
args = parser.parse_args()
if not args.prefix.isidentifier() or Path(args.progress_file).name != args.progress_file:
    parser.error('Use simple trial prefix and progress filename')
catalog_file = root / args.catalog
catalog = json.loads(catalog_file.read_text())
if catalog['status'] != 'validated' or len(catalog['datasets']) != args.expected_count:
    raise RuntimeError('The complete fixed replacement sequence set must be materialized')
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
batch = root / 'results' / (args.prefix + '_batch_' + stamp)
batch.mkdir(parents=True)
record = {'started_utc': datetime.now(timezone.utc).isoformat(), 'status': 'running',
    'catalog_sha256': hashlib.sha256(catalog_file.read_bytes()).hexdigest(),
    'replacement_data': True, 'target_label': catalog['datasets'][0]['target_label'],
    'catalog': args.catalog, 'expected_count': args.expected_count,
    'include_profiles': args.include_profiles, 'steps': []}
def save():
    text = json.dumps(record, indent=2) + '\n'
    (batch / 'run_record.json').write_text(text)
    (root / args.progress_file).write_text(text)

def run(dataset, profile=False):
    name = dataset.get('profile_trial' if profile else 'protocol_trial') or args.prefix + ('_profile_' if profile else '_') + dataset['sequence_id']
    trial = root / 'results' / name
    existing = trial / 'run_record.json'
    manifest = root / 'author-data' / dataset['name'] / 'source_manifest.json'
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    if digest != dataset['source_manifest_sha256']:
        raise RuntimeError('Frozen dataset manifest changed')
    step = {'trial': name, 'profile': profile, 'source_manifest_sha256': digest}
    record['steps'].append(step)
    if existing.exists():
        prior = json.loads(existing.read_text())
        if prior['status'] != 'validated' or prior['frames'] != dataset['frames'] or prior['source_provenance_sha256'] != digest or prior.get('target_label', 'vehicle') != dataset['target_label']:
            raise RuntimeError('Existing trial is incomplete or differs; inspect rather than overwrite: ' + name)
        for measurement in prior['measurements']:
            output = trial / 'workspace/results' / measurement['method']
            if hashlib.sha256(output.read_bytes()).hexdigest() != measurement['output_sha256']:
                raise RuntimeError('Existing output changed: ' + str(output))
        step.update(status='reused_verified', run_record_sha256=hashlib.sha256(existing.read_bytes()).hexdigest())
        save()
        return
    command = [sys.executable, str(root / 'run_recorded_trial.py'), '--trial', name,
        '--frames', str(dataset['frames']), '--source-video', dataset['name'],
        '--data-root', str(root / 'author-data'), '--target-label', dataset['target_label'],
        '--timeout-seconds', '14400']
    if dataset.get('guard_empty_metrics'):
        command.append('--guard-empty-metrics')
    if profile:
        command.extend(['--profile-from', dataset.get('protocol_trial') or args.prefix + '_' + dataset['sequence_id']])
    step.update(status='running', command=command, started_utc=datetime.now(timezone.utc).isoformat())
    save()
    with (batch / (name + '.log')).open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    step.update(returncode=result.returncode, ended_utc=datetime.now(timezone.utc).isoformat())
    if result.returncode:
        step['status'] = 'failed'
        save()
        raise RuntimeError('Dataset trial failed: ' + name)
    completed = json.loads(existing.read_text())
    if completed['status'] != 'validated':
        raise RuntimeError('Trial process finished without validation: ' + name)
    step.update(status='validated', run_record_sha256=hashlib.sha256(existing.read_bytes()).hexdigest())
    save()
    print(name, 'validated', flush=True)

save()
try:
    for dataset in catalog['datasets']:
        run(dataset)
    if args.include_profiles:
        for dataset in catalog['datasets']:
            run(dataset, profile=True)
    record['status'] = 'validated'
except Exception as error:
    record.update(status='failed', error=repr(error))
    raise
finally:
    record['ended_utc'] = datetime.now(timezone.utc).isoformat()
    save()
    print(batch / 'run_record.json', flush=True)
