"""Materialize the preregistered 13 replacement sequences, never selecting by model F1."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import zipfile
import cv2
import numpy as np

root = Path(__file__).resolve().parent
selection_file = root / 'visdrone_selection.json'
selection = json.loads(selection_file.read_text())
download = json.loads((root / 'visdrone_download.json').read_text())
if not selection['complete_count_target'] or len(selection['selected']) != 13:
    raise RuntimeError('The fixed selection must contain all 13 eligible sequences')
archive = root / 'downloads/VisDrone-VID-test-dev.zip'
with archive.open('rb') as stream:
    if hashlib.sha256(stream.read()).hexdigest() != selection['source_archive_sha256']:
        raise RuntimeError('Source archive changed')
decision = json.loads((root / 'decisions.json').read_text()).get('replacement_video_authorization')
if not decision:
    raise RuntimeError('Replacement data requires the recorded user decision')
datasets = []
with zipfile.ZipFile(archive) as bundle:
    all_names = bundle.namelist()
    for sequence in selection['selected']:
        names = sorted(name for name in all_names if '/sequences/' + sequence + '/' in name
                       and name.lower().endswith(('.jpg', '.jpeg', '.png')))
        selected = names[::24]
        name = 'replacement_drone_' + sequence + '_stride24'
        dataset = root / 'author-data' / name
        manifest_file = dataset / 'source_manifest.json'
        if manifest_file.exists():
            raise RuntimeError('Preserve existing extraction: ' + name)
        (dataset / 'src').mkdir(parents=True, exist_ok=True)
        manifest = {
            'status': 'running', 'started_utc': datetime.now(timezone.utc).isoformat(),
            'dataset_name': name, 'sequence_id': sequence, 'source_kind': 'Drone',
            'source_url': 'https://github.com/VisDrone/VisDrone-Dataset',
            'archive_sha256': download['sha256'], 'replacement_authorized': True,
            'replacement_reason': 'Original DDS Drone alias mapping unavailable; user explicitly allows changed-data reproduction',
            'provenance_kind': 'Official VID test-dev replacement, selected before model inference',
            'selection_manifest_sha256': hashlib.sha256(selection_file.read_bytes()).hexdigest(),
            'source_index_stride': 24, 'sampling_fps': None, 'physical_timebase_verified': False,
            'source_frame_count': len(names), 'source_members_selected': selected,
            'python': sys.version, 'opencv': cv2.__version__, 'frames': [],
        }
        manifest_file.write_text(json.dumps(manifest, indent=2) + '\n')
        dimensions = set()
        for index, member in enumerate(selected):
            encoded = bundle.read(member)
            image = cv2.imdecode(np.frombuffer(encoded, dtype=np.uint8), cv2.IMREAD_COLOR)
            if image is None:
                raise RuntimeError('Unreadable original frame: ' + member)
            path = dataset / 'src' / ('%010d.png' % index)
            if not cv2.imwrite(str(path), image):
                raise RuntimeError('Could not write PNG')
            height, width = image.shape[:2]
            dimensions.add((width, height))
            manifest['frames'].append({'frame': path.name, 'source_member': member,
                'source_sha256': hashlib.sha256(encoded).hexdigest(),
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size})
        if len(dimensions) != 1:
            raise RuntimeError('Sequence has varying dimensions: ' + sequence)
        manifest.update(status='validated', frame_count=len(selected), dimensions=sorted(dimensions),
                        total_png_bytes=sum(frame['bytes'] for frame in manifest['frames']),
                        ended_utc=datetime.now(timezone.utc).isoformat())
        manifest_file.write_text(json.dumps(manifest, indent=2) + '\n')
        datasets.append({'name': name, 'sequence_id': sequence, 'frames': len(selected),
            'source_manifest_sha256': hashlib.sha256(manifest_file.read_bytes()).hexdigest(),
            'dimensions': sorted(dimensions), 'target_label': 'persons'})
        print(name, len(selected), flush=True)
report = {'status': 'validated', 'replacement_data': True, 'datasets': datasets,
          'selection_sha256': hashlib.sha256(selection_file.read_bytes()).hexdigest(),
          'total_sampled_frames': sum(dataset['frames'] for dataset in datasets),
          'timebase': 'index stride 24; physical FPS not asserted'}
(root / 'derived_visdrone_manifest.json').write_text(json.dumps(report, indent=2) + '\n')
