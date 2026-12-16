"""Audit all 7/9/13 clips and export a clearly labeled changed-data comparison."""
import argparse
import ast
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
from run_awstream_replay import measure

root = Path(__file__).resolve().parent
MODEL = 'cfa9a1483faf30c7d073188a337721a1ed489998262f6adef0cbf6c5b7a72fb5'
COMMIT = '1bf6dae64f65b91606321ae7b60c1ce7abb849a1'


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def expected_clips():
    clips = [
        {'genre': 'Traffic', 'sequence': 'trafficcam_1', 'frames': 306,
         'source_video': 'trafficcam_1', 'profile': 'tf210_quality_profile306', 'provenance': 'canonical author PNG'},
        {'genre': 'Traffic', 'sequence': 'trafficcam_2', 'frames': 60,
         'source_video': 'trafficcam_2', 'profile': 'tf210_quality_profile_trafficcam2_60', 'provenance': 'canonical author PNG'}]
    traffic = json.loads((root / 'derived_cdnet_manifest.json').read_text())
    drone = json.loads((root / 'derived_visdrone_manifest.json').read_text())
    dash = json.loads((root / 'dashcam_acquisition_plan.json').read_text())
    if len(traffic['datasets']) != 5 or len(drone['datasets']) != 13 or len(dash['video_ids']) != 9:
        raise RuntimeError('Frozen three-genre source counts changed')
    for genre, catalog, prefix, provenance in [
            ('Traffic', traffic, 'tf210_cdnet', 'replacement CDnet'),
            ('Drone', drone, 'tf210_drone', 'replacement VisDrone VID test-dev')]:
        for dataset in catalog['datasets']:
            clips.append({'genre': genre, 'sequence': dataset['sequence_id'], 'frames': dataset['frames'],
                          'source_video': dataset['name'],
                          'profile': prefix + '_profile_' + dataset['sequence_id'], 'provenance': provenance,
                          'source_manifest_sha256': dataset['source_manifest_sha256']})
    for video_id in dash['video_ids']:
        clips.append({'genre': 'Dashcam', 'sequence': video_id, 'frames': 600,
                      'source_video': 'author_dashcam_' + video_id + '_1fps',
                      'profile': 'tf210_profile_dashcam_' + video_id + '_600',
                      'provenance': 'author-listed source reacquired in 2026'})
    return clips


def author_namespace(workspace, record):
    definitions = [node for node in ast.parse((workspace / 'examine.py').read_text()).body
                   if isinstance(node, ast.FunctionDef) and node.name in ['parse', 'filter', 'iou', 'eval']]
    if len(definitions) != 4:
        raise RuntimeError('Shared author evaluator changed')
    ns = {'relevant_classes': record.get('target_label', 'vehicle'), 'iou_thresh': .3}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), str(workspace / 'examine.py'), 'exec'), ns)
    return ns


def dds_evaluation(workspace, record):
    ns = author_namespace(workspace, record)
    gt_row = next(row for row in record['measurements'] if row['method'].endswith('_gt'))
    dds_row = next(row for row in record['measurements'] if '_dds_' in row['method'])
    gt_end, gt = ns['parse'](str(workspace / 'results' / gt_row['method']), True)
    end, pred = ns['parse'](str(workspace / 'results' / dds_row['method']), False)
    if gt_end != record['frames'] - 1 or end != gt_end:
        raise RuntimeError('DDS/GT actual output frame range differs from the full clip')
    values = ns['eval'](end, pred, gt, .3, .5, .04, .04)
    tp, fp, fn = values[:3]
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
    if (round(f1, 3) if f1 is not None else None) != dds_row['F1_from_author_examine']:
        raise RuntimeError('Recomputed DDS F1 differs from recorded author CLI')
    eligible = [len(ns['filter'](boxes, True, .3, .5, .04, .04)) for boxes in gt.values()]
    all_areas = sum(len(ns['filter'](boxes, True, .3, .5, 1., 1.)) for boxes in gt.values())
    reference = {'eligible_GT_boxes': sum(eligible), 'frames_with_eligible_GT': sum(n > 0 for n in eligible),
                 'GT_boxes_before_area_filter': all_areas,
                 'area_filter_removed_fraction': 1 - sum(eligible) / all_areas if all_areas else None}
    return gt_row, dds_row, f1, [tp, fp, fn], reference


def quality_evaluations(workspace, record):
    ns = author_namespace(workspace, record)
    gt_row = next(row for row in record['measurements'] if row['method'].endswith('_gt'))
    _, gt = ns['parse'](str(workspace / 'results' / gt_row['method']), True)
    points = []
    for row in record['measurements']:
        if '_mpeg_' not in row['method']:
            continue
        end, pred = ns['parse'](str(workspace / 'results' / row['method']), False)
        if end != record['frames'] - 1:
            raise RuntimeError('Static output does not cover the complete clip')
        tp, fp, fn = ns['eval'](end, pred, gt, .3, .5, .04, .04)[:3]
        denominator = 2 * tp + fp + fn
        f1 = 2 * tp / denominator if denominator else None
        if (round(f1, 3) if f1 is not None else None) != row['F1_from_author_examine']:
            raise RuntimeError('Static exact counts disagree with recorded author F1')
        resolution, qp = row['method'].split('_mpeg_')[1].split('_')
        points.append({'method': row['method'], 'resolution': float(resolution), 'qp': int(qp),
                       'total_bytes': row['total_bytes'], 'F1': f1, 'TP': tp, 'FP': fp, 'FN': fn,
                       'output_sha256': row['output_sha256']})
    if len(points) != 24:
        raise RuntimeError('The main baseline needs every measured quality configuration')
    return points


def verified_native(profile, profile_record):
    input_file = root / 'results' / profile / 'awstream-inputs/manifest.json'
    if not input_file.exists():
        return None
    inputs = json.loads(input_file.read_text())
    if inputs['profile_run_record_sha256'] != sha(root / 'results' / profile / 'run_record.json'):
        raise RuntimeError('Native input does not refer to current validated profiling record')
    expected_protocol = sha(root / 'AWSTREAM_REPLAY_PROTOCOL.md')
    for path in sorted((root / 'results').glob('awstream_replay_' + profile + '_*/run_record.json')):
        replay = json.loads(path.read_text())
        if replay['status'] != 'validated' or replay['input_manifest_sha256'] != sha(input_file):
            continue
        if replay['protocol_sha256'] != expected_protocol or inputs['replay_protocol_sha256'] != expected_protocol:
            continue
        if replay['model_sha256'] != MODEL or replay['data_manifest_sha256'] != profile_record['data_manifest_sha256']:
            raise RuntimeError('Native baseline differs in model or input frames')
        for name, digest in replay['log_sha256'].items():
            if sha(path.parent / name) != digest:
                raise RuntimeError('Native raw log changed')
        if sha(path.parent / 'manifest.json') != sha(input_file):
            raise RuntimeError('Native archived input snapshot changed')
        # Derive the chosen cycle again from actual receiver logs after the frozen boundary.
        with (path.parent / 'server.log').open('rb') as stream:
            stream.seek(replay['measurement_log_start_byte'])
            lines = stream.read().decode().splitlines()
        events = []
        pattern = re.compile(r'received data, level: (\d+), frame: (\d+), payload: (\d+), wire: (\d+)')
        for line in lines:
            match = pattern.search(line)
            if not match:
                continue
            level, segment, payload, wire = map(int, match.groups())
            if not events and segment != 1:
                continue
            events.append({'level': level, 'segment_id': segment, 'payload_bytes': payload, 'wire_bytes': wire})
            if len(events) == inputs['segment_count']:
                break
        result = measure(events, inputs)
        if result != replay['measurement']:
            raise RuntimeError('Actual native receiver log does not reproduce recorded metrics')
        return {**result, 'replay_record': str(path.relative_to(root)), 'replay_record_sha256': sha(path),
                'build_record_sha256': replay['build_record_sha256']}
    return None


def audit(verify_inputs=False, include_static=False, check_native=True, progress_file='comparison_progress.json'):
    if verify_inputs:
        if sha(root / 'models/faster_rcnn_resnet101_coco_2018_01_28/frozen_inference_graph.pb') != MODEL:
            raise RuntimeError('Actual fixed pretrained model file changed')
        if subprocess.check_output(['git', '-C', str(root / 'upstream'), 'diff', 'HEAD', '--'], text=True):
            raise RuntimeError('Current author tracked sources changed')
    entries, rows, static_rows = [], [], []
    for clip in expected_clips():
        entry = {**clip, 'profile_validated': False, 'native_validated': False}
        entries.append(entry)
        path = root / 'results' / clip['profile'] / 'run_record.json'
        if not path.exists():
            continue
        record = json.loads(path.read_text())
        if record['status'] != 'validated':
            entry['profile_state'] = record['status']
            continue
        if record['frames'] != clip['frames'] or record['model_sha256'] != MODEL or record['upstream_commit'] != COMMIT:
            raise RuntimeError('Clip/model/commit differs from fixed protocol: ' + clip['profile'])
        if record.get('source_video', 'trafficcam_1') != clip['source_video']:
            raise RuntimeError('Profile refers to a different source video')
        expected_target = 'persons' if clip['genre'] == 'Drone' else 'vehicle'
        if record.get('target_label', 'vehicle') != expected_target or record['upstream_tracked_diff']:
            raise RuntimeError('Task class or author source differs from fixed protocol')
        if record['precision_environment']['NVIDIA_TF32_OVERRIDE'] != '0' or not record['gpu_devices_created']:
            raise RuntimeError('GPU precision configuration or execution evidence missing')
        if record['requirements_lock_sha256'] != sha(root / 'requirements-tf210.lock'):
            raise RuntimeError('Inference dependency lock changed')
        if clip.get('source_manifest_sha256') and record['source_provenance_sha256'] != clip['source_manifest_sha256']:
            raise RuntimeError('Replacement catalog/input hash differs')
        workspace = path.parent / 'workspace'
        trial_manifest_file = path.parent / 'trial_manifest.json'
        if sha(trial_manifest_file) != record['data_manifest_sha256']:
            raise RuntimeError('Current profile frame manifest changed')
        trial_manifest = json.loads(trial_manifest_file.read_text())
        if len(trial_manifest['frames']) != clip['frames']:
            raise RuntimeError('Input manifest has a different number of sampled frames')
        if record.get('source_provenance_sha256'):
            source_manifest = root / 'author-data' / clip['source_video'] / 'source_manifest.json'
            if sha(source_manifest) != record['source_provenance_sha256']:
                raise RuntimeError('Current extraction/source manifest changed')
            provenance = json.loads(source_manifest.read_text())
            if provenance['status'] != 'validated':
                raise RuntimeError('Source extraction is not validated')
            if clip['genre'] == 'Dashcam' and provenance['source_url'] != 'https://www.youtube.com/watch?v=' + clip['sequence']:
                raise RuntimeError('Dashcam source URL differs from the fixed nine-clip plan')
        if verify_inputs:
            gt_method = next(row['method'] for row in record['measurements'] if row['method'].endswith('_gt'))
            frames_dir = path.parent / 'dataset' / gt_method[:-3] / 'src'
            for index, frame in enumerate(trial_manifest['frames']):
                if frame['frame'] != '%010d.png' % index or sha(frames_dir / frame['frame']) != frame['sha256']:
                    raise RuntimeError('Actual sampled input frame changed')
        grid = set()
        quality_count = 0
        for measurement in record['measurements']:
            output = workspace / 'results' / measurement['method']
            if sha(output) != measurement['output_sha256'] or measurement['frame_count'] != clip['frames']:
                raise RuntimeError('Full-profile output hash/frame coverage mismatch')
            if '_mpeg_' in measurement['method']:
                quality_count += 1
                resolution, qp = measurement['method'].split('_mpeg_')[1].split('_')
                grid.add((float(resolution), int(qp)))
        if quality_count != 24 or grid != {(r, q) for r in [.8, .7, .5] for q in [26, 28, 30, 32, 34, 36, 38, 40]}:
            raise RuntimeError('Incomplete 24-configuration profile grid')
        entry.update(profile_validated=True, profile_record_sha256=sha(path))
        if include_static:
            gt, dds, f1, counts, reference = dds_evaluation(workspace, record)
            if gt['total_bytes'] <= 0:
                raise RuntimeError('GT encoded size is not positive')
            static_rows.append({**clip, **reference, 'target_label': expected_target,
                                'GT_bytes': gt['total_bytes'], 'DDS_bytes': dds['total_bytes'], 'DDS_F1': f1,
                                'DDS_TP_FP_FN': counts, 'DDS_normalized_bytes': dds['total_bytes'] / gt['total_bytes'],
                                'profile_record_sha256': sha(path), 'model_sha256': MODEL,
                                'evaluator_sha256': sha(workspace / 'examine.py'),
                                'static_configurations': quality_evaluations(workspace, record)})
        native = verified_native(clip['profile'], record) if check_native else None
        if native is None:
            continue
        entry['native_validated'] = True
        gt, dds, f1, counts, reference = dds_evaluation(workspace, record)
        if native['frames'] != clip['frames'] or gt['total_bytes'] <= 0:
            raise RuntimeError('Incomplete full-clip paired comparison')
        rows.append({**clip, 'target_label': record.get('target_label', 'vehicle'),
                     **reference,
                     'GT_bytes': gt['total_bytes'], 'DDS_bytes': dds['total_bytes'], 'DDS_F1': f1,
                     'DDS_TP_FP_FN': counts, 'DDS_normalized_bytes': dds['total_bytes'] / gt['total_bytes'],
                     'AWStream_bytes': native['media_bytes'], 'AWStream_F1': native['F1'],
                     'AWStream_normalized_bytes': native['media_bytes'] / gt['total_bytes'],
                     'raw_byte_saving_1_minus_DDS_over_AW': 1 - dds['total_bytes'] / native['media_bytes'],
                     'DDS_no_less_accurate': f1 >= native['F1'] if f1 is not None and native['F1'] is not None else None,
                     'native_selected_levels': native['selected_levels'],
                     'profile_record_sha256': sha(path), 'native_record': native['replay_record'],
                     'native_record_sha256': native['replay_record_sha256'],
                     'native_build_record_sha256': native['build_record_sha256']})
    expected = {'Traffic': 7, 'Dashcam': 9, 'Drone': 13}
    counts = {genre: {'expected': number,
                     'profile_validated': sum(e['profile_validated'] for e in entries if e['genre'] == genre),
                     'paired_native_validated': sum(e['native_validated'] for e in entries if e['genre'] == genre)}
              for genre, number in expected.items()}
    complete = all(c['profile_validated'] == c['paired_native_validated'] == c['expected'] for c in counts.values())
    if len(entries) != 29 or len({e['profile'] for e in entries}) != 29:
        raise RuntimeError('Scope is not the fixed 29 unique clips')
    if len({row['native_build_record_sha256'] for row in rows}) > 1:
        raise RuntimeError('Paired native results mix different builds')
    profiles_complete = all(c['profile_validated'] == c['expected'] for c in counts.values())
    result = {'status': ('all_changed_data_measurements_validated' if complete else 'incomplete') if check_native
                       else ('all_profiles_validated' if profiles_complete else 'incomplete'),
              'checked_utc': datetime.now(timezone.utc).isoformat(), 'counts': counts,
              'scope': 'Changed-data common profile audit; main static comparison is user-approved and native replay is supplementary' if not check_native
                       else 'Changed-data DDS vs native AWStream segment-trace replay; does not assert exact original Figure9/55% or physical network reproduction',
              'native_checked': check_native,
              'generator_sha256': sha(Path(__file__)), 'entries': entries, 'paired_rows': rows,
              'static_profile_rows': static_rows}
    (root / progress_file).write_text(json.dumps(result, indent=2) + '\n')
    return result


def export(result):
    # Completion of this artifact requires all original requested genre counts.
    if result['status'] != 'all_changed_data_measurements_validated':
        raise RuntimeError('All 7 Traffic / 9 Dashcam / 13 Drone profiles and paired native measurements are required')
    os.environ.setdefault('MPLCONFIGDIR', str(root / '.uv-cache/matplotlib'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse
    import numpy as np
    rows = result['paired_rows']
    summary = {}
    plt.rcParams.update({'pdf.fonttype': 42, 'svg.fonttype': 'none', 'font.size': 9})
    fig, axes = plt.subplots(1, 3, figsize=(14, 6.2), sharey=True)
    fig.subplots_adjust(bottom=.32, top=.84, left=.06, right=.98, wspace=.15)
    for ax, genre in zip(axes, ['Traffic', 'Dashcam', 'Drone']):
        subset = [row for row in rows if row['genre'] == genre]
        summary[genre] = {}
        for method, color, marker in [('DDS', '#1263A0', 'o'), ('AWStream', '#B4521E', 's')]:
            valid = [row for row in subset if row[method + '_F1'] is not None]
            xs = [row[method + '_normalized_bytes'] for row in valid]
            ys = [row[method + '_F1'] for row in valid]
            summary[genre][method] = {'N': len(valid), 'undefined_N': len(subset) - len(valid),
                'mean_normalized_bytes': statistics.mean(xs) if xs else None,
                'std_normalized_bytes_population': statistics.pstdev(xs) if xs else None,
                'mean_F1': statistics.mean(ys) if ys else None,
                'std_F1_population': statistics.pstdev(ys) if ys else None}
            if not valid:
                continue
            ax.scatter(xs, ys, c=color, marker=marker, alpha=.25, s=19)
            label = method + (' replay' if method == 'AWStream' else '') + ' (n=' + str(len(valid)) + ')'
            ax.scatter(statistics.mean(xs), statistics.mean(ys), c=color, marker=marker, s=65, label=label)
            if len(valid) > 1:
                covariance = np.cov(np.array([xs, ys]), bias=True)
                eigenvalues, vectors = np.linalg.eigh(covariance)
                eigenvalues = np.maximum(eigenvalues, 0)
                angle = math.degrees(math.atan2(vectors[1, 1], vectors[0, 1]))
                ax.add_patch(Ellipse((statistics.mean(xs), statistics.mean(ys)), 2 * math.sqrt(eigenvalues[1]),
                                    2 * math.sqrt(eigenvalues[0]), angle=angle, color=color, alpha=.14))
        ax.set_title(genre + ' (N=' + str(len(subset)) + ')')
        ax.set_xlabel('Encoded media bytes / GT encoded bytes')
        ax.set_ylim(-.025, 1.025)
        right = max((row[key] for row in subset for key in ['DDS_normalized_bytes', 'AWStream_normalized_bytes']), default=1.)
        ax.set_xlim(0, max(right * 1.10, .05))
        ax.grid(alpha=.2)
        ax.legend(loc='upper center', bbox_to_anchor=(.5, -.20), fontsize=7, frameon=False)
    axes[0].set_ylabel('F1 against the original-quality model output')
    fig.suptitle('Changed-data reproduction: DDS vs native AWStream segment replay')
    fig.text(.06, .055, 'Mean and population 1-sigma ellipses across clips. Offline full-clip profiles; 60 s warmup; unlimited loopback; 33 ms segment clock.\n'
             'Traffic/Dashcam: author vehicle group. Drone: author persons group [1,2,4]. Not exact original Figure 9 or physical network performance.', fontsize=8)
    for suffix in ['png', 'pdf', 'svg']:
        fig.savefig(root / ('changed_data_comparison.' + suffix), dpi=180)
    plt.close(fig)
    with (root / 'changed_data_comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(key for row in rows for key in row)))
        writer.writeheader()
        writer.writerows(rows)
    output = {**result, 'summary': summary, 'matplotlib': matplotlib.__version__}
    (root / 'changed_data_comparison.json').write_text(json.dumps(output, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--export', action='store_true')
    args = parser.parse_args()
    result = audit(verify_inputs=args.export)
    print(json.dumps(result['counts'], indent=2))
    if args.export:
        export(result)
        subprocess.run([str(root / '.venv-tf210/bin/python'), str(root / 'audit_trial_settings.py'), '--require-complete'], check=True)
        print('Complete changed-data comparison exported; original-paper fidelity limits remain explicit')
