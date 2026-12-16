"""Build size-exact native AWStream segment traces from measured DDS quality profiles."""
import argparse
import ast
import copy
import csv
import hashlib
import json
from pathlib import Path
import re
import struct

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--trial', required=True)
args = parser.parse_args()
trial = root / 'results' / args.trial
record = json.loads((trial / 'run_record.json').read_text())
if record['status'] != 'validated':
    raise RuntimeError('Input profiling trial must be validated')
workspace = trial / 'workspace'
destination = trial / 'awstream-inputs'
destination.mkdir(exist_ok=True)
statistics = {Path(row['video-name']).name: row for row in csv.DictReader((workspace / 'stats').open())}
gt_name = next(row['method'] for row in record['measurements'] if row['method'].endswith('_gt'))
video_name = gt_name[:-3]
batch_size = int(statistics[gt_name]['batch-size'])
frame_count = record['frames']
intervals = [(start, min(start + batch_size, frame_count)) for start in range(0, frame_count, batch_size)]
quality = [row for row in record['measurements'] if '_mpeg_' in row['method']]
if len(quality) != 24:
    raise RuntimeError('A complete 24-configuration measured profile is required')

logs = []
visited = set()
def collect(name):
    if name in visited:
        return
    visited.add(name)
    parent = root / 'results' / name
    source = json.loads((parent / 'run_record.json').read_text())
    logs.append(parent / 'protocol.log')
    if 'reused_from' in source:
        collect(source['reused_from']['trial'])
collect(args.trial)
sizes = {}
for path in logs:
    current = None
    for line in path.read_text().splitlines():
        if 'Running in MPEG mode with resolution' in line:
            current = Path(line.rsplit(' on ', 1)[1]).name.strip()
        match = re.search(r'batch (\d+) to (\d+) with a total size of ([0-9.eE+-]+)KB', line)
        if match and current:
            start, end = map(int, match.group(1, 2))
            count = round(float(match[3]) * 1024)
            previous = sizes.setdefault(current, {}).setdefault((start, end), count)
            if previous != count:
                raise RuntimeError('Conflicting measured encoder trace')

source = workspace / 'examine.py'
nodes = []
for node in ast.parse(source.read_text()).body:
    if isinstance(node, ast.FunctionDef) and node.name in ['parse', 'filter', 'iou', 'eval']:
        node = copy.deepcopy(node)
        if node.name == 'eval':
            # Preserve all author matching/counting statements; skip unused ratios, including 0/0.
            node.body[-1] = ast.Return(value=ast.Tuple(elts=[ast.Name(id=name, ctx=ast.Load()) for name in ['tp','fp','fn','count']], ctx=ast.Load()))
        nodes.append(node)
namespace = {'relevant_classes': record.get('target_label', 'vehicle'), 'iou_thresh': .3}
module = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
exec(compile(module, str(source), 'exec'), namespace)
_, gt = namespace['parse'](str(workspace / 'results' / gt_name), True)
first = trial / 'dataset' / video_name / 'src/0000000000.png'
with first.open('rb') as stream:
    width, height = struct.unpack('>II', stream.read(24)[16:24])
items = []
for measured in quality:
    name = measured['method']
    path = workspace / 'results' / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != measured['output_sha256']:
        raise RuntimeError('Measured detector output changed')
    if set(sizes.get(name, {})) != set(intervals) or sum(sizes[name].values()) != measured['total_bytes']:
        raise RuntimeError('Incomplete or non-exact per-segment encoder trace: ' + name)
    _, predictions = namespace['parse'](str(path), False)
    counts = []
    for start, end in intervals:
        local_gt = {index: gt[frame] for index, frame in enumerate(range(start, end))}
        local_pred = {index: predictions[frame] for index, frame in enumerate(range(start, end))}
        counts.append(namespace['eval'](end-start-1, local_pred, local_gt, .3, .5, .04, .04)[:3])
    tp, fp, fn = (sum(row[i] for row in counts) for i in range(3))
    exact = 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
    rounded = round(exact, 3) if exact is not None else None
    if rounded != measured['F1_from_author_examine']:
        raise RuntimeError('Segment counts do not reproduce measured author F1')
    resolution, qp = name.split('_mpeg_')[1].split('_')
    configuration = {'width': int(width * float(resolution)) // 2 * 2, 'skip': 0, 'quant': int(qp)}
    items.append({**measured, 'resolution': float(resolution), 'configuration': configuration,
                  'exact_F1': exact, 'profile_accuracy': exact if exact is not None else 0.0,
                  'segment_bytes': [sizes[name][interval] for interval in intervals], 'segment_counts': counts})
frontier = sorted([item for item in items if not any(
    other['total_bytes'] < item['total_bytes'] and other['profile_accuracy'] > item['profile_accuracy']
    for other in items)], key=lambda item: item['total_bytes'])
with (destination / 'profile.csv').open('w', newline='') as stream:
    writer = csv.writer(stream)
    for item in frontier:
        c = item['configuration']
        writer.writerow([item['total_bytes']/len(intervals)*8/33, c['width'], c['skip'], c['quant'], item['profile_accuracy']])
with (destination / 'source.csv').open('w', newline='') as source_file, (destination / 'stat.csv').open('w', newline='') as stat_file:
    writer, stats_writer = csv.writer(source_file), csv.writer(stat_file)
    for item in frontier:
        c = item['configuration']
        for index, (size, counts) in enumerate(zip(item['segment_bytes'], item['segment_counts']), 1):
            writer.writerow([c['width'], 0, c['quant'], index, size])
            stats_writer.writerow([index, c['width'], 0, c['quant'], *counts])
        writer.writerow([c['width'], 0, c['quant'], len(intervals)+1, 0])
manifest = {'status': 'validated', 'profile_trial': args.trial, 'frames': frame_count,
    'profile_run_record_sha256': hashlib.sha256((trial / 'run_record.json').read_bytes()).hexdigest(),
    'model_sha256': record['model_sha256'], 'data_manifest_sha256': record['data_manifest_sha256'],
    'batch_size': batch_size, 'segment_intervals': intervals, 'segment_count': len(intervals),
    'target_label': record.get('target_label', 'vehicle'), 'native_tick_ms': 33,
    'replay_protocol_sha256': hashlib.sha256((root / 'AWSTREAM_REPLAY_PROTOCOL.md').read_bytes()).hexdigest(),
    'evaluator_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'log_sources': {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in logs},
    'frontier': frontier, 'all_configuration_count': len(items),
    'csv_sha256': {name: hashlib.sha256((destination/name).read_bytes()).hexdigest() for name in ['profile.csv','source.csv','stat.csv']},
    'empty_accuracy_policy': 'Undefined accuracy is retained as null; native unused profile accuracy field uses 0 only for control ordering, not a reported perfect F1.'}
(destination / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(destination, 'validated;', len(frontier), 'native profile levels,', len(intervals), 'segments')
