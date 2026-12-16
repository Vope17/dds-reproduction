"""Continue the authorized full catalog after the current producers finish; never restart them."""
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

root = Path(__file__).resolve().parent
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
trial = root / 'results' / ('full_pipeline_' + stamp)
trial.mkdir(parents=True)
lock = (root / '.full_pipeline.lock').open('w')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
shutil.copy2(root / 'dashcam_acquisition_plan.json', trial / 'dashcam_plan.json')
record = {'status': 'waiting_for_current_producers', 'started_utc': datetime.now(timezone.utc).isoformat(),
          'scope': 'Full authorized changed-data collection and measurement; native replay is supplementary, no automatic paper/55% success claim',
          'supervisor_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'waiting_for': ['cdnet_batch_progress.json', 'dashcam_acquisition_progress.json'],
          'steps': []}


def save():
    text = json.dumps(record, indent=2) + '\n'
    (trial / 'run_record.json').write_text(text)
    (root / 'full_pipeline_progress.json').write_text(text)


def phase(name, command):
    step = {'name': name, 'command': command, 'started_utc': datetime.now(timezone.utc).isoformat(), 'status': 'running'}
    record['steps'].append(step)
    record['status'] = 'running_' + name
    save()
    with (trial / (name + '.log')).open('w') as log:
        process = subprocess.Popen(command, cwd=root.parents[2], stdout=log, stderr=subprocess.STDOUT)
        step['pid'] = process.pid
        save()
        result = process.wait()
    step.update(returncode=result, ended_utc=datetime.now(timezone.utc).isoformat(),
                log_sha256=hashlib.sha256((trial / (name + '.log')).read_bytes()).hexdigest())
    if result:
        step['status'] = 'failed'
        raise RuntimeError('Pipeline phase failed; retain outputs and inspect before retry: ' + name)
    step['status'] = 'validated_process_exit'
    save()
    print(name, 'finished', flush=True)


save()
try:
    deadline = time.monotonic() + 12 * 3600
    while True:
        if time.monotonic() > deadline:
            raise RuntimeError('Bounded producer wait expired; inspect existing processes, do not restart from observation timeout')
        try:
            producers = {name: json.loads((root / name).read_text()) for name in record['waiting_for']}
        except json.JSONDecodeError:
            time.sleep(.2)
            continue
        if any(producer['status'] == 'failed' for producer in producers.values()):
            raise RuntimeError('An existing producer failed; retain its original evidence')
        if all(producer['status'] == 'validated' for producer in producers.values()):
            break
        time.sleep(5)
    catalog_file = root / 'derived_dashcam_manifest.json'
    catalog = json.loads(catalog_file.read_text())
    fixed_ids = json.loads((trial / 'dashcam_plan.json').read_text())['video_ids']
    if catalog['status'] != 'validated' or [dataset['sequence_id'] for dataset in catalog['datasets']] != fixed_ids or len(fixed_ids) != 9:
        raise RuntimeError('The complete nine-source frozen Dashcam catalog is required')
    record.update(producer_gate_validated_utc=datetime.now(timezone.utc).isoformat(),
                  producer_record_sha256={name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in record['waiting_for']},
                  dashcam_catalog_sha256=hashlib.sha256(catalog_file.read_bytes()).hexdigest())
    shutil.copy2(catalog_file, trial / 'dashcam_catalog.json')
    save()
    launcher = str(root / 'run_author.sh')
    data_python = str(root / '.venv-data/bin/python')
    report_python = str(root / '.venv-report/bin/python')
    phase('dashcam_gpu', ['bash', launcher, 'dashcam-batch-tf210'])
    phase('traffic_analysis', [report_python, str(root / 'analyze_dataset_batch.py'),
                              '--catalog', 'derived_cdnet_manifest.json', '--trial-prefix', 'tf210_cdnet',
                              '--prefix', 'cdnet_quality', '--expected-count', '5'])
    phase('dashcam_analysis', [report_python, str(root / 'analyze_dataset_batch.py'),
                              '--catalog', 'derived_dashcam_manifest.json', '--trial-prefix', 'tf210_dashcam',
                              '--prefix', 'dashcam_quality', '--expected-count', '9'])
    native_plan = {'fixed_utc': datetime.now(timezone.utc).isoformat(),
                   'catalog_sha256': record['dashcam_catalog_sha256'],
                   'profile_trials': [dataset['profile_trial'] for dataset in catalog['datasets']],
                   'selection_rule': 'All nine fixed author-listed Dashcam clips; no outcome filtering; native replay is supplementary'}
    plan_file = trial / 'native_dashcam_plan.json'
    plan_file.write_text(json.dumps(native_plan, indent=2) + '\n')
    phase('native_dashcam_supplement', [data_python, str(root / 'run_awstream_batch.py'),
                                      '--plan', str(plan_file.relative_to(root))])
    # This gate is for the supplementary 29-clip artifact, not a claim about the
    # unpublished original AWStream selection or fulfillment of the whole goal.
    phase('paired_artifact_audit', [report_python, str(root / 'finalize_comparison.py'), '--export'])
    record['status'] = 'measurements_and_supplementary_artifacts_finished'
except Exception as error:
    record.update(status='failed', error=repr(error))
    raise
finally:
    record['ended_utc'] = datetime.now(timezone.utc).isoformat()
    save()
    fcntl.flock(lock, fcntl.LOCK_UN)
    lock.close()
    print(trial / 'run_record.json', flush=True)
