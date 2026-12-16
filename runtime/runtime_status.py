"""Read kernel process identities for this project's long jobs across tool sessions."""
from datetime import datetime, timezone
import json
from pathlib import Path

root = Path(__file__).resolve().parent


def process(pid, expected):
    try:
        folder = Path('/proc') / str(pid)
        command = (folder / 'cmdline').read_bytes().decode(errors='replace').split('\0')
        state = (folder / 'stat').read_text().rsplit(')', 1)[1].split()[0]
        belongs = str(root / expected) in command
        return {'pid': pid, 'state': state, 'matches_project_command': belongs,
                'live': belongs and state != 'Z'}
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return {'pid': pid, 'live': False, 'observation': 'process exited during inspection'}


jobs = []
for name, filename, script in [
        ('gpu_pipeline', 'full_pipeline_progress.json', 'continue_full_pipeline.py'),
        ('main_report', 'main_static_report_progress.json', 'finalize_static_comparison.py'),
        ('main_report_revision', 'final_report_revision_progress.json', 'revise_static_report.py')]:
    file = root / filename
    if not file.exists():
        continue
    record = json.loads(file.read_text())
    owners = []
    for folder in Path('/proc').glob('[0-9]*'):
        found = process(int(folder.name), script)
        if found.get('matches_project_command'):
            owners.append(found)
    job = {'name': name, 'record_status': record['status'], 'matching_processes': owners,
           'verified_live': any(owner['live'] for owner in owners)}
    if name == 'gpu_pipeline' and record.get('steps'):
        step = record['steps'][-1]
        job['phase'] = step['name']
        if step.get('pid') and step['status'] == 'running':
            expected = {'dashcam_gpu': 'run_drone_batch.py',
                        'traffic_analysis': 'analyze_dataset_batch.py',
                        'dashcam_analysis': 'analyze_dataset_batch.py',
                        'native_dashcam_supplement': 'run_awstream_batch.py',
                        'paired_artifact_audit': 'finalize_comparison.py'}.get(step['name'])
            if expected:
                job['phase_process'] = process(step['pid'], expected)
    jobs.append(job)
result = {'checked_utc': datetime.now(timezone.utc).isoformat(), 'jobs': jobs,
          'scope': 'Run with host process visibility. Liveness uses actual /proc process identity and state, not status/lock files alone.'}
(root / 'runtime_status.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
