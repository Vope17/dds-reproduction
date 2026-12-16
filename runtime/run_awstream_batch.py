"""Run a frozen list of native replays, reusing only hash-verified full cycles."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from run_awstream_replay import measure

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--plan', required=True)
parser.add_argument('--producer-progress')
parser.add_argument('--profile-timeout-seconds', type=int, default=14400)
args = parser.parse_args()
plan_file = root / args.plan
plan = json.loads(plan_file.read_text())
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
batch = root / 'results' / ('awstream_batch_' + stamp)
batch.mkdir(parents=True)
(batch / 'plan.json').write_bytes(plan_file.read_bytes())
record = {'status': 'running', 'started_utc': datetime.now(timezone.utc).isoformat(),
          'plan_sha256': hashlib.sha256(plan_file.read_bytes()).hexdigest(), 'steps': []}


def save():
    text = json.dumps(record, indent=2) + '\n'
    (batch / 'run_record.json').write_text(text)
    (root / 'awstream_batch_progress.json').write_text(text)


save()
try:
    for trial in plan['profile_trials']:
        step = {'profile_trial': trial, 'status': 'preparing'}
        record['steps'].append(step)
        save()
        if args.producer_progress:
            step['status'] = 'waiting_for_profile'
            step['waiting_started_utc'] = datetime.now(timezone.utc).isoformat()
            save()
            deadline = time.monotonic() + args.profile_timeout_seconds
            source_record = root / 'results' / trial / 'run_record.json'
            while True:
                if time.monotonic() > deadline:
                    raise RuntimeError('Bounded profile wait expired; inspect producer rather than restart it')
                try:
                    source_state = json.loads(source_record.read_text())['status'] if source_record.exists() else 'not_started'
                    producer_state = json.loads((root / args.producer_progress).read_text())['status']
                except json.JSONDecodeError:
                    # Producer writes a small status snapshot; a read during replacement
                    # is transient, not evidence that the GPU process terminated.
                    time.sleep(.2)
                    continue
                if source_state == 'validated':
                    break
                if source_state == 'failed' or producer_state in ['failed', 'validated']:
                    raise RuntimeError('Producer terminated without the required validated profile: ' + trial)
                time.sleep(5)
        with (batch / (trial + '.log')).open('w') as log:
            subprocess.run([sys.executable, str(root / 'prepare_awstream_inputs.py'), '--trial', trial],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
            input_file = root / 'results' / trial / 'awstream-inputs/manifest.json'
            digest = hashlib.sha256(input_file.read_bytes()).hexdigest()
            step['input_manifest_sha256'] = digest
            candidates = []
            for path in sorted((root / 'results').glob('awstream_replay_' + trial + '_*/run_record.json')):
                prior = json.loads(path.read_text())
                if (prior['status'] == 'validated' and prior['input_manifest_sha256'] == digest and
                    prior['build_record_sha256'] == hashlib.sha256((root / 'awstream_build.json').read_bytes()).hexdigest()):
                    candidates.append(path)
            if not candidates:
                step['status'] = 'running'
                save()
                subprocess.run([sys.executable, str(root / 'run_awstream_replay.py'), '--profile-trial', trial],
                               stdout=log, stderr=subprocess.STDOUT, check=True)
                candidates = sorted((root / 'results').glob('awstream_replay_' + trial + '_*/run_record.json'))
                candidates = [path for path in candidates if json.loads(path.read_text())['status'] == 'validated'
                              and json.loads(path.read_text())['input_manifest_sha256'] == digest
                              and json.loads(path.read_text())['build_record_sha256'] == hashlib.sha256((root / 'awstream_build.json').read_bytes()).hexdigest()]
            # First valid exact-input run, not the best-performing observed run.
            selected = candidates[0]
            prior = json.loads(selected.read_text())
            if hashlib.sha256((selected.parent / 'manifest.json').read_bytes()).hexdigest() != digest:
                raise RuntimeError('Archived replay input changed')
            for name, expected in prior['log_sha256'].items():
                if hashlib.sha256((selected.parent / name).read_bytes()).hexdigest() != expected:
                    raise RuntimeError('Replay log changed')
            recomputed = measure(prior['receiver_events'], json.loads(input_file.read_text()))
            if recomputed != prior['measurement']:
                raise RuntimeError('Receiver measurements do not recompute exactly')
            step.update(status='validated', replay_record=str(selected.relative_to(root)),
                        replay_record_sha256=hashlib.sha256(selected.read_bytes()).hexdigest(),
                        measurement=recomputed)
            save()
            print(trial, 'native replay validated', flush=True)
    record['status'] = 'validated'
except Exception as error:
    record.update(status='failed', error=repr(error))
    raise
finally:
    record['ended_utc'] = datetime.now(timezone.utc).isoformat()
    save()
    print(batch / 'run_record.json', flush=True)
