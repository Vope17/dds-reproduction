"""Prepare an isolated author-data batch for CPU or GPU protocol checks."""
import hashlib
import argparse
import json
import re
from pathlib import Path
import yaml
from task_adapter import materialize_task
from runtime_identifiers import valid_identifier

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--trial', default='cpu_first15')
parser.add_argument('--frames', type=int, default=15)
parser.add_argument('--source-video', default='trafficcam_1')
parser.add_argument('--data-root', type=Path, help='Explicit derived author-source dataset root')
parser.add_argument('--target-label', choices=['vehicle', 'persons'], default='vehicle')
parser.add_argument('--guard-empty-metrics', action='store_true')
args = parser.parse_args()
if not valid_identifier(args.trial):
    parser.error('Invalid local trial name')
if not re.fullmatch(r'[A-Za-z0-9_-]+', args.source_video):
    parser.error('Invalid source video identifier')
data_root = args.data_root.resolve() if args.data_root else root / 'upstream/dataset'
source_dir = data_root / args.source_video / 'src'
provenance = None
if args.data_root:
    provenance = json.loads((source_dir.parent / 'source_manifest.json').read_text())
    if provenance['status'] != 'validated':
        parser.error('Derived source extraction must be validated first')
    original_source = provenance['source_url'] in (root / 'upstream/README.md').read_text()
    decision = json.loads((root / 'decisions.json').read_text()).get('replacement_video_authorization')
    if not original_source and not (decision and provenance.get('replacement_authorized') is True):
        parser.error('Source must be original or explicitly documented under the replacement authorization')
available = len(list(source_dir.glob('*.png')))
if not 1 <= args.frames <= available:
    parser.error('frames must be in 1..%d for %s' % (available, args.source_video))
trial = root / 'results' / args.trial
video_name = '%s_first%d' % (args.source_video, args.frames)
workspace = trial / 'workspace'
workspace.mkdir(parents=True, exist_ok=True)
for name in ['backend', 'frontend', 'dds_utils.py', 'play_video.py']:
    dest = trial / name
    if not dest.exists():
        dest.symlink_to(root / 'upstream' / name)
for name in ['entrance.py', 'examine.py']:
    dest = workspace / name
    if not dest.exists():
        dest.symlink_to(root / 'upstream/workspace' / name)
dest = workspace / 'frozen_inference_graph.pb'
if not dest.exists():
    dest.symlink_to(root / 'models/faster_rcnn_resnet101_coco_2018_01_28/frozen_inference_graph.pb')
data = trial / 'dataset' / video_name / 'src'
data.mkdir(parents=True, exist_ok=True)
frames = []
for i in range(args.frames):
    source = source_dir / ('%010d.png' % i)
    target = data / source.name
    if not target.exists():
        target.symlink_to(source)
    frames.append({'frame': source.name, 'sha256': hashlib.sha256(source.read_bytes()).hexdigest()})
if provenance:
    expected = {frame['frame']: frame['sha256'] for frame in provenance['frames']}
    if any(expected.get(frame['frame']) != frame['sha256'] for frame in frames):
        raise RuntimeError('Derived frame differs from its extraction manifest')
config = yaml.safe_load((root / 'upstream/workspace/configuration.yml').read_text())
config['data_dir'] = str(trial / 'dataset')
config['default']['video_name'] = video_name
config['default']['debug_mode'] = False
for instance in config['instances']:
    if 'debug_mode' in instance:
        instance['debug_mode'] = False
(workspace / 'configuration.yml').write_text(yaml.safe_dump(config))
(workspace / 'results').mkdir(exist_ok=True)
if args.target_label == 'persons' or args.guard_empty_metrics:
    materialize_task(root, trial, workspace, args.target_label)
(trial / 'trial_manifest.json').write_text(json.dumps({
    'purpose': 'Protocol functional trial, not paper latency results',
    'source': '%s first %d frames' % (args.source_video, args.frames),
    'provenance': provenance or 'Canonical author PNGs from fixed clean commit',
    'target_label': args.target_label,
    'frames': frames, 'config_differences': ['video name/data path', 'debug artifacts disabled'],
    'methods': ['gt', 'mpeg QP36', 'mpeg QP26', 'dds']}, indent=2))
print(workspace)
