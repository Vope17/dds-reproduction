"""Acquire the fixed nine unfiltered city-drive author URLs, preserving every record."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parent
plan_file = root / 'dashcam_acquisition_plan.json'
plan = json.loads(plan_file.read_text())
readme = root / 'upstream/README.md'
if hashlib.sha256(readme.read_bytes()).hexdigest() != plan['source_readme_sha256']:
    raise RuntimeError('Frozen author source listing changed')
listed = []
for line in readme.read_text().splitlines():
    if line.startswith('| city drive around'):
        columns = [item.strip() for item in line.strip().strip('|').split('|')]
        if columns[2] == 'dashcam' and not columns[4]:
            listed.append(columns[3].strip('<>').split('v=')[1])
if listed != plan['video_ids'] or len(listed) != 9:
    raise RuntimeError('Fixed nine-clip plan differs from the original source rows')
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
batch = root / 'results' / ('dashcam_acquisition_' + stamp)
batch.mkdir(parents=True)
shutil.copy2(plan_file, batch / 'plan.json')
record = {'status': 'running', 'started_utc': datetime.now(timezone.utc).isoformat(),
          'plan_sha256': hashlib.sha256(plan_file.read_bytes()).hexdigest(), 'steps': []}
catalog = {'status': 'materializing', 'plan_sha256': record['plan_sha256'], 'datasets': []}


def save():
    text = json.dumps(record, indent=2) + '\n'
    (batch / 'run_record.json').write_text(text)
    (root / 'dashcam_acquisition_progress.json').write_text(text)
    (root / 'derived_dashcam_manifest.json').write_text(json.dumps(catalog, indent=2) + '\n')


def run(command, label):
    with (batch / (label + '.log')).open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError('Acquisition step failed; preserve and inspect ' + str(batch / (label + '.log')))


save()
try:
    for video_id in plan['video_ids']:
        step = {'video_id': video_id, 'status': 'running', 'started_utc': datetime.now(timezone.utc).isoformat()}
        record['steps'].append(step)
        save()
        download = root / ('source_download_' + video_id + '.json')
        if not download.exists():
            run([sys.executable, str(root / 'download_author_video.py'), video_id], video_id + '_download')
        metadata = json.loads(download.read_text())
        if metadata['status'] != 'download_validated':
            raise RuntimeError('Existing source attempt is incomplete; inspect before retrying: ' + video_id)
        with (root / metadata['output']).open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != metadata['sha256']:
                raise RuntimeError('Downloaded source hash changed: ' + video_id)
        dataset_name = 'author_dashcam_' + video_id + '_1fps'
        manifest = root / 'author-data' / dataset_name / 'source_manifest.json'
        if not manifest.exists():
            run([sys.executable, str(root / 'extract_author_video.py'), video_id, '--kind', 'dashcam'], video_id + '_extract')
        source = json.loads(manifest.read_text())
        if source['status'] != 'validated' or source['frame_count'] != 600:
            raise RuntimeError('Source is not a complete 600-frame extraction: ' + video_id)
        for frame in source['frames']:
            image = manifest.parent / 'src' / frame['frame']
            if hashlib.sha256(image.read_bytes()).hexdigest() != frame['sha256']:
                raise RuntimeError('Extracted frame changed: ' + str(image))
        dataset = {'name': dataset_name, 'sequence_id': video_id, 'frames': source['frame_count'],
                   'target_label': 'vehicle', 'guard_empty_metrics': True,
                   'source_manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest(),
                   'dimensions': source['dimensions'],
                   'protocol_trial': 'tf210_dashcam_' + video_id + '_600',
                   'profile_trial': 'tf210_profile_dashcam_' + video_id + '_600'}
        catalog['datasets'].append(dataset)
        step.update(status='validated', ended_utc=datetime.now(timezone.utc).isoformat(),
                    source_manifest_sha256=dataset['source_manifest_sha256'])
        save()
        print(video_id, '600 frames validated', flush=True)
    catalog.update(status='validated', total_sampled_frames=sum(d['frames'] for d in catalog['datasets']))
    record['status'] = 'validated'
except Exception as error:
    record.update(status='failed', error=repr(error))
    raise
finally:
    record['ended_utc'] = datetime.now(timezone.utc).isoformat()
    save()
    print(batch / 'run_record.json', flush=True)
