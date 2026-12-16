"""Extract the fixed five road-surveillance replacement sequences from official archives."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile
import cv2
import numpy as np

root = Path(__file__).resolve().parent
plan_file = root / 'traffic_replacement_plan.json'
plan = json.loads(plan_file.read_text())
datasets = []
archives = []
for entry in plan['datasets']:
    archive = root / 'downloads' / ('cdnet_' + entry['sequence'] + '.zip')
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    with zipfile.ZipFile(archive) as bundle:
        bad = bundle.testzip()
        if bad:
            raise RuntimeError('Archive CRC failed: ' + bad)
        names = sorted(name for name in bundle.namelist() if '/input/' in name
                       and name.lower().endswith(('.jpg', '.jpeg', '.png')))
        if not names:
            raise RuntimeError('No source frames found in ' + archive.name)
        chosen = names[::entry['index_stride']]
        if entry['frame_limit'] is not None:
            chosen = chosen[:entry['frame_limit']]
        name = 'replacement_traffic_cdnet_' + entry['sequence']
        dataset = root / 'author-data' / name
        manifest_file = dataset / 'source_manifest.json'
        if manifest_file.exists():
            raise RuntimeError('Preserve this extraction: ' + name)
        (dataset / 'src').mkdir(parents=True, exist_ok=True)
        manifest = {'status': 'running', 'started_utc': datetime.now(timezone.utc).isoformat(),
            'dataset_name': name, 'source_kind': 'Traffic', 'source_url': entry['url'],
            'archive_sha256': digest, 'replacement_authorized': True,
            'replacement_reason': 'User-authorized public road-surveillance replacement for unavailable historical DDS clips',
            'provenance_kind': 'CDnet public input imagery; motion-mask annotations are not used as detector GT',
            'selection_plan_sha256': hashlib.sha256(plan_file.read_bytes()).hexdigest(),
            'source_frame_count': len(names), 'source_index_stride': entry['index_stride'],
            'publisher_nominal_fps': entry.get('publisher_nominal_fps'),
            'physical_timebase_verified': False, 'frame_limit': entry['frame_limit'],
            'opencv': cv2.__version__, 'frames': []}
        manifest_file.write_text(json.dumps(manifest, indent=2) + '\n')
        dimensions = set()
        for index, member in enumerate(chosen):
            encoded = bundle.read(member)
            image = cv2.imdecode(np.frombuffer(encoded, np.uint8), cv2.IMREAD_COLOR)
            if image is None:
                raise RuntimeError('Unreadable source image: ' + member)
            path = dataset / 'src' / ('%010d.png' % index)
            if not cv2.imwrite(str(path), image):
                raise RuntimeError('Could not write extracted PNG')
            dimensions.add((image.shape[1], image.shape[0]))
            manifest['frames'].append({'frame': path.name, 'source_member': member,
                'source_sha256': hashlib.sha256(encoded).hexdigest(),
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size})
        if len(dimensions) != 1:
            raise RuntimeError('Varying source dimensions')
        manifest.update(status='validated', frame_count=len(chosen), dimensions=sorted(dimensions),
                        total_png_bytes=sum(frame['bytes'] for frame in manifest['frames']),
                        ended_utc=datetime.now(timezone.utc).isoformat())
        manifest_file.write_text(json.dumps(manifest, indent=2) + '\n')
        datasets.append({'name': name, 'sequence_id': entry['sequence'], 'frames': len(chosen),
            'target_label': 'vehicle', 'guard_empty_metrics': True,
            'source_manifest_sha256': hashlib.sha256(manifest_file.read_bytes()).hexdigest(),
            'dimensions': sorted(dimensions)})
        archives.append({'file': archive.name, 'bytes': archive.stat().st_size, 'sha256': digest, 'crc_ok': True, 'url': entry['url']})
        print(name, len(chosen), flush=True)
(root / 'derived_cdnet_manifest.json').write_text(json.dumps({'status': 'validated', 'datasets': datasets,
    'archives': archives, 'total_sampled_frames': sum(d['frames'] for d in datasets)}, indent=2) + '\n')
