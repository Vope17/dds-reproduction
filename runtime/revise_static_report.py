"""Archive the original waiter's export, then regenerate it with the padding fix."""
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from finalize_comparison import sha

root = Path(__file__).resolve().parent
ARTIFACTS = ['static_comparison.' + suffix for suffix in ['json', 'csv', 'png', 'pdf', 'svg']]
ARTIFACTS += ['static_comparison_quality_points.csv', 'STATIC_COMPARISON_REPORT.md', 'static_profile_audit.json']


def read_record(file):
    try:
        return json.loads(file.read_text())
    except json.JSONDecodeError:
        return None


def main():
    revision = json.loads((root / 'plot_padding_revision.json').read_text())
    original = read_record(root / 'main_static_report_progress.json')
    if original is None:
        raise RuntimeError('Retry observation after the original waiter finishes writing its record')
    expected_source = revision['new_generator_sha256']
    if sha(root / 'finalize_static_comparison.py') != expected_source:
        raise RuntimeError('The reviewed padding fix changed; review it before scheduling a new export')
    if original['generator_sha256_at_launch'] != revision['previous_generator_sha256']:
        raise RuntimeError('Original waiter identity differs from the archived source')
    lock = (root / '.main_report_revision.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    previous_file = root / 'final_report_revision_progress.json'
    previous = read_record(previous_file) if previous_file.exists() else None
    if previous and previous['status'] == 'fresh_final_report_ready_for_visual_review':
        raise RuntimeError('This revision is already exported; inspect its artifacts instead of repeating it')
    folder = root / 'results' / ('main_report_revision_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    folder.mkdir(parents=True)
    record = {'status': 'waiting_for_original_main_report', 'started_utc': datetime.now(timezone.utc).isoformat(),
              'pid': os.getpid(), 'python_version': sys.version,
              'generator_sha256': sha(Path(__file__)), 'new_report_generator_sha256': expected_source,
              'requirements_report_lock_sha256': sha(root / 'requirements-report.lock'),
              'original_waiter_pid': original['pid'], 'original_waiter_started_utc': original['started_utc'],
              'original_loaded_source_sha256': original['generator_sha256_at_launch'], 'steps': [],
              'scope': 'Reporting revision only. No inference, input selection, metric or baseline changes. Manual final visual review remains required.'}

    def save():
        text = json.dumps(record, indent=2) + '\n'
        (folder / 'run_record.json').write_text(text)
        previous_file.write_text(text)

    def phase(name, command):
        step = {'name': name, 'command': command, 'started_utc': datetime.now(timezone.utc).isoformat()}
        record['steps'].append(step)
        record['status'] = name
        save()
        log_file = folder / (name + '.log')
        with log_file.open('w') as log:
            result = subprocess.run(command, cwd=root, stdout=log, stderr=subprocess.STDOUT)
        step.update(returncode=result.returncode, ended_utc=datetime.now(timezone.utc).isoformat(), log_sha256=sha(log_file))
        save()
        if result.returncode:
            raise RuntimeError('Reporting phase failed; preserve its evidence: ' + name)

    main_lock = (root / '.main_static_report.lock').open('a')
    acquired_main = False
    save()
    try:
        deadline = time.monotonic() + 96 * 3600
        while True:
            if time.monotonic() > deadline:
                raise RuntimeError('Bounded wait expired; inspect existing workers rather than restart them')
            current = read_record(root / 'main_static_report_progress.json')
            if current is not None:
                if current['pid'] != original['pid'] or current['started_utc'] != original['started_utc']:
                    raise RuntimeError('The original waiter was replaced; inspect the new lineage')
                if current['status'] == 'failed':
                    raise RuntimeError('Original main report failed; retain the original diagnostics')
                if current['status'] == 'validated_complete_main_comparison' and current.get('ended_utc'):
                    try:
                        fcntl.flock(main_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        acquired_main = True
                        break
                    except BlockingIOError:
                        pass
            time.sleep(10)
        if sha(root / 'static_comparison.json') != current['final_artifact_sha256']:
            raise RuntimeError('Initial main artifact differs from its producer record')
        initial = json.loads((root / 'static_comparison.json').read_text())
        if initial['status'] != 'validated_complete_main_comparison' or len(initial['rows']) != 29 or initial['curve_point_count'] != 696:
            raise RuntimeError('Full 29-clip initial export is required before revising it')
        archive = folder / 'initial_export'
        archive.mkdir()
        for name in ARTIFACTS + ['main_static_report_progress.json']:
            shutil.copy2(root / name, archive / name)
        shutil.copy2(root / revision['archived_generator'], archive / 'original_loaded_report_source.py')
        record['initial_export_sha256'] = {name: sha(archive / name) for name in ARTIFACTS}
        record['initial_export_note'] = 'The original waiter retained its launch-time source; its self-reported generator field read the later on-disk file. The archived launch record and source identify the actual original code.'
        if sha(root / 'finalize_static_comparison.py') != expected_source:
            raise RuntimeError('Reviewed report source changed while waiting')
        phase('fresh_main_export', [str(root / '.venv-report/bin/python'), str(root / 'finalize_static_comparison.py'), '--export'])
        fresh = json.loads((root / 'static_comparison.json').read_text())
        if fresh['generator_sha256'] != expected_source or not fresh['input_files_rehashed']:
            raise RuntimeError('Fresh export lacks the reviewed source or actual input verification')
        for key in ['rows', 'summary', 'curve_point_count']:
            if fresh[key] != initial[key]:
                raise RuntimeError('A plot-only revision changed measurement results: ' + key)
        for name in ['static_comparison.csv', 'static_comparison_quality_points.csv']:
            if sha(root / name) != record['initial_export_sha256'][name]:
                raise RuntimeError('Plot-only revision changed a numerical CSV')
        phase('full_settings_audit', [str(root / '.venv-tf210/bin/python'), str(root / 'audit_trial_settings.py'), '--require-complete'])
        record.update(status='fresh_final_report_ready_for_visual_review', numerical_results_unchanged=True,
                      final_artifact_sha256={name: sha(root / name) for name in ARTIFACTS},
                      final_settings_audit_sha256=sha(root / 'trial_settings_audit.json'), manual_visual_review='pending')
        revision.update(status='fresh_final_export_completed_pending_manual_visual_review',
                        final_revision_record=str((folder / 'run_record.json').relative_to(root)))
        (root / 'plot_padding_revision.json').write_text(json.dumps(revision, indent=2) + '\n')
    except Exception as error:
        record.update(status='failed', error=repr(error))
        raise
    finally:
        record['ended_utc'] = datetime.now(timezone.utc).isoformat()
        save()
        if acquired_main:
            fcntl.flock(main_lock, fcntl.LOCK_UN)
        main_lock.close()
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()
        print(folder / 'run_record.json', flush=True)


if __name__ == '__main__':
    main()
