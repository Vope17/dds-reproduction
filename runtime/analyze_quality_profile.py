"""Analyze validated measurements using the unchanged author's evaluation functions."""
import ast
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import os
import textwrap
from runtime_identifiers import valid_identifier

root = Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR', str(root / '.uv-cache/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser()
parser.add_argument('--record', default='quality_profile306_run_record.json')
parser.add_argument('--trial', default='tf210_quality_profile306')
parser.add_argument('--prefix', default='quality_profile306')
args = parser.parse_args()
if not valid_identifier(args.prefix) or not valid_identifier(args.trial):
    parser.error('Use ASCII letters, numbers, underscores and hyphens for trial and output prefix')
record_path = root / args.record
record = json.loads(record_path.read_text())
if record['status'] != 'validated':
    raise RuntimeError('Only analyze validated runs')
workspace = root / 'results' / args.trial / 'workspace'
source = workspace / 'examine.py'
author_tree = ast.parse(source.read_text())
nodes = [node for node in author_tree.body if isinstance(node, ast.FunctionDef)
         and node.name in ['parse', 'filter', 'iou', 'eval']]
if len(nodes) != 4:
    raise RuntimeError('Author evaluation interface changed')
target = record.get('target_label', 'vehicle')
namespace = {'relevant_classes': target, 'iou_thresh': 0.3}
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), 'exec'), namespace)
gt_name = next(row['method'] for row in record['measurements'] if row['method'].endswith('_gt'))
frame_count = record['frames']
video = record.get('source_video', 'trafficcam_1')
_, gt = namespace['parse'](str(workspace / 'results' / gt_name), True)
eligible_gt_counts = [len(namespace['filter'](boxes, True, .3, .5, .04, .04)) for boxes in gt.values()]
all_area_gt_count = sum(len(namespace['filter'](boxes, True, .3, .5, 1.0, 1.0)) for boxes in gt.values())
reference_diagnostics = {
    'eligible_GT_boxes': sum(eligible_gt_counts),
    'frames_with_eligible_GT': sum(count > 0 for count in eligible_gt_counts),
    'GT_boxes_before_area_filter': all_area_gt_count,
    'area_filter_removed_fraction': 1 - sum(eligible_gt_counts) / all_area_gt_count if all_area_gt_count else None,
    'definition': 'Per-frame GT detections of the task class at confidence >=.3; eligible counts apply the unchanged max-area .04. No clip exclusion or metric change.'}
gt_bytes = next(row['total_bytes'] for row in record['measurements'] if row['method'] == gt_name)
measurements = []
for row in record['measurements']:
    output = workspace / 'results' / row['method']
    if hashlib.sha256(output.read_bytes()).hexdigest() != row['output_sha256']:
        raise RuntimeError('Output changed: ' + row['method'])
    if row['method'] == gt_name:
        continue
    end, pred = namespace['parse'](str(output), False)
    if end != frame_count - 1 or sorted(pred) != list(range(frame_count)):
        raise RuntimeError('Incomplete source output')
    item = {**row, 'normalized_bytes': row['total_bytes'] / gt_bytes}
    for threshold in [0.5, 0.3]:
        values = namespace['eval'](end, pred, gt, 0.3, threshold, 0.04, 0.04)
        tp, fp, fn = values[:3]
        denominator = 2 * tp + fp + fn
        exact = 2 * tp / denominator if denominator else None
        item['evaluation_pred_%s' % threshold] = {
            'tp': tp, 'fp': fp, 'fn': fn, 'F1_exact': exact, 'F1_author_rounded': values[-1]}
        if threshold == 0.5 and values[-1] != row['F1_from_author_examine']:
            raise RuntimeError('Author function extraction disagrees with author CLI output')
    if '_mpeg_' in row['method']:
        item['resolution'] = float(row['method'].split('_mpeg_')[1].split('_')[0])
        item['qp'] = int(row['method'].split('_')[-1])
    measurements.append(item)

quality = [row for row in measurements if '_mpeg_' in row['method']]
dds = next(row for row in measurements if '_dds_' in row['method'])
if len(quality) != 24:
    raise RuntimeError('Expected all 24 paper quality configurations')

def score(row):
    return row['evaluation_pred_0.5']['F1_exact']

# Mirror awstream/awstream's strict-both dominance rule; no runtime controller claim.
finite_quality = [row for row in quality if score(row) is not None]
frontier = sorted([row for row in finite_quality if not any(
    other['total_bytes'] < row['total_bytes'] and score(other) > score(row)
    for other in finite_quality)], key=lambda row: row['total_bytes'])
at_least_dds = [row for row in finite_quality if score(dds) is not None and score(row) >= score(dds)]
minimum_for_dds = min(at_least_dds, key=lambda row: row['total_bytes']) if at_least_dds else None
budget_candidates = [row for row in finite_quality if row['total_bytes'] <= dds['total_bytes']]
best_at_budget = max(budget_candidates, key=score) if budget_candidates else None
report = {
    'scope': 'Single author %s sample, %d frames; static quality profile, not full AWStream' % (video, frame_count),
    'run_record_sha256': hashlib.sha256(record_path.read_bytes()).hexdigest(),
    'author_eval_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'evaluator': 'Four task-specific author functions loaded from trial workspace/examine.py; label/zero-division patches are documented in task_adapter.json' if record.get('task_adapter_sha256') else 'Four unchanged author evaluation functions; confidence sensitivity is separately labeled',
    'shared_evaluation': {'class': target, 'iou': 0.3, 'gt_confidence': 0.3, 'max_area': 0.04},
    'reference_diagnostics': reference_diagnostics,
    'undefined_metric_policy': 'F1 is null for zero denominator; rows remain in CSV. No undefined point is ranked or plotted as perfect accuracy.',
    'main_prediction_confidence': 0.5, 'sensitivity_prediction_confidence': 0.3,
    'normalization_bytes': gt_bytes, 'measurements': measurements,
    'pareto_rule': 'Exclude if another measured configuration has strictly lower bytes and strictly higher F1; matches official AWStream profiling source',
    'pareto_methods': [row['method'] for row in frontier],
    'minimum_static_bytes_with_F1_at_least_DDS': minimum_for_dds,
    'best_static_quality_with_bytes_at_most_DDS': best_at_budget,
    'awstream_source_commit': subprocess.check_output(
        ['git', '-C', str(root / 'awstream-upstream'), 'rev-parse', 'HEAD'], text=True).strip(),
    'matplotlib': matplotlib.__version__,
    'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'report_requirements_lock_sha256': hashlib.sha256((root / 'requirements-report.lock').read_bytes()).hexdigest(),
}
(root / (args.prefix + '_analysis.json')).write_text(json.dumps(report, indent=2) + '\n')
fields = ['method', 'resolution', 'qp', 'total_bytes', 'normalized_bytes',
          'tp_pred_0.5', 'fp_pred_0.5', 'fn_pred_0.5', 'F1_exact_pred_0.5', 'F1_rounded_pred_0.5',
          'tp_pred_0.3', 'fp_pred_0.3', 'fn_pred_0.3', 'F1_exact_pred_0.3', 'F1_rounded_pred_0.3']
with (root / (args.prefix + '.csv')).open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    for row in measurements:
        entry = {key: row.get(key, '') for key in fields[:5]}
        for threshold in [0.5, 0.3]:
            evaluation = row['evaluation_pred_%s' % threshold]
            for key in ['tp', 'fp', 'fn']:
                entry['%s_pred_%s' % (key, threshold)] = evaluation[key]
            entry['F1_exact_pred_%s' % threshold] = evaluation['F1_exact']
            entry['F1_rounded_pred_%s' % threshold] = evaluation['F1_author_rounded']
        writer.writerow(entry)

plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                     'svg.fonttype': 'none', 'pdf.fonttype': 42})
fig, ax = plt.subplots(figsize=(8.6, 6.0))
fig.subplots_adjust(bottom=0.32, top=0.90, left=0.10, right=0.98)
for resolution, color in [(0.8, '#2563eb'), (0.7, '#0d9488'), (0.5, '#a855f7')]:
    rows = sorted([row for row in quality if row['resolution'] == resolution], key=lambda row: row['total_bytes'])
    ax.plot([row['normalized_bytes'] for row in rows], [score(row) for row in rows],
            'o-', color=color, lw=1.3, ms=4, alpha=0.8, label='Full-frame quality, resolution %s' % resolution)
ax.plot([row['normalized_bytes'] for row in frontier], [score(row) for row in frontier],
        '--', color='#334155', lw=1, label='Static profile frontier (AWStream dominance rule)')
if score(dds) is not None:
    ax.scatter([dds['normalized_bytes']], [score(dds)], marker='*', s=180, color='#dc2626',
               zorder=5, label='DDS, QP 36 / 26')
    ax.annotate('DDS: %.6f F1' % score(dds), (dds['normalized_bytes'], score(dds)),
                xytext=(-55, 18), textcoords='offset points', color='#b91c1c')
label = video
if video.startswith('replacement_drone_'):
    label = 'Drone ' + video.removeprefix('replacement_drone_').removesuffix('_stride24')
elif video.startswith('author_dashcam_'):
    label = 'Dashcam ' + video.removeprefix('author_dashcam_').removesuffix('_1fps')
elif video.startswith('replacement_traffic_cdnet_'):
    label = 'CDnet ' + video.removeprefix('replacement_traffic_cdnet_')
ax.set(xlabel='Transmitted bytes / author GT encoded bytes', ylabel='F1 (prediction confidence 0.5)',
       title='DDS and measured quality profile — %s, %d frames' % (label, frame_count))
ax.grid(alpha=0.2)
finite_scores = [score(row) for row in measurements if score(row) is not None]
ax.set_ylim(max(-.025, min(finite_scores) - .04), min(1.03, max(finite_scores) + .06)) if finite_scores else ax.set_ylim(0, 1)
ax.legend(loc='upper center', bbox_to_anchor=(.5, -.20), ncol=2, frameon=False, fontsize=8)
fig.text(0.5, 0.025, textwrap.fill('Single video; target %s; eligible GT boxes %d in %d/%d frames; GT confidence 0.3, IoU 0.3, max box area 0.04. Not the full Figure 9 / AWStream runtime.' % (target, reference_diagnostics['eligible_GT_boxes'], reference_diagnostics['frames_with_eligible_GT'], frame_count), 115),
         ha='center', fontsize=8, color='#475569')
for suffix in ['png', 'pdf', 'svg']:
    fig.savefig(root / (args.prefix + '.' + suffix), dpi=180, bbox_inches='tight')
plt.close(fig)
print(json.dumps({'quality_configurations': len(quality), 'dds_exact_F1': score(dds),
    'minimum_static_bytes_for_DDS_F1': minimum_for_dds['method'] if minimum_for_dds else None,
    'best_at_DDS_byte_budget': best_at_budget['method'] if best_at_budget else None}, indent=2))
