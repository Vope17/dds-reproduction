"""Export the user-approved 24-configuration main comparison, preserving missing targets."""
import argparse
import csv
from datetime import datetime, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import statistics
import time
from finalize_comparison import audit, expected_clips, sha

root = Path(__file__).resolve().parent


def select_static(points, target):
    if target is None:
        return None
    eligible = [point for point in points if point['F1'] is not None and point['F1'] >= target]
    return min(eligible, key=lambda p: (p['total_bytes'], -p['F1'], p['resolution'], p['qp'], p['method'])) if eligible else None


def comparison_rows(profiles):
    rows, all_points = [], []
    for profile in profiles:
        points = profile['static_configurations']
        chosen = select_static(points, profile['DDS_F1'])
        budget = [point for point in points if point['F1'] is not None and point['total_bytes'] <= profile['DDS_bytes']]
        best_budget = min(budget, key=lambda p: (-p['F1'], p['total_bytes'], p['resolution'], p['qp'], p['method'])) if budget else None
        row = {key: value for key, value in profile.items() if key != 'static_configurations'}
        row.update(target_status='undefined_DDS_F1' if profile['DDS_F1'] is None else 'matched' if chosen else 'unattained',
                   zero_F1_target=profile['DDS_F1'] == 0 if profile['DDS_F1'] is not None else False,
                   static_method=chosen['method'] if chosen else None,
                   static_resolution=chosen['resolution'] if chosen else None,
                   static_qp=chosen['qp'] if chosen else None,
                   static_bytes=chosen['total_bytes'] if chosen else None,
                   static_F1=chosen['F1'] if chosen else None,
                   static_normalized_bytes=chosen['total_bytes'] / profile['GT_bytes'] if chosen else None,
                   static_F1_minus_DDS_F1=chosen['F1'] - profile['DDS_F1'] if chosen else None,
                   byte_saving_at_DDS_target=1 - profile['DDS_bytes'] / chosen['total_bytes'] if chosen else None,
                   best_static_F1_at_DDS_budget=best_budget['F1'] if best_budget else None,
                   best_static_method_at_DDS_budget=best_budget['method'] if best_budget else None,
                   measured_configurations=len(points))
        rows.append(row)
        all_points.extend({'genre': profile['genre'], 'sequence': profile['sequence'], 'frames': profile['frames'],
                           'GT_bytes': profile['GT_bytes'], 'eligible_GT_boxes': profile['eligible_GT_boxes'],
                           'profile_record_sha256': profile['profile_record_sha256'], **point} for point in points)
    return rows, all_points


def distribution(values):
    values = [value for value in values if value is not None]
    return {'N': len(values), 'mean': statistics.mean(values) if values else None,
            'population_std_1sigma': statistics.pstdev(values) if values else None}


def summarize(rows):
    result = {}
    for genre, total in [('Traffic', 7), ('Dashcam', 9), ('Drone', 13)]:
        group = [row for row in rows if row['genre'] == genre]
        pairs = [row for row in group if row['target_status'] == 'matched']
        result[genre] = {'expected_N': total, 'measured_N': len(group), 'matched_N': len(pairs),
                        'unattained_N': sum(row['target_status'] == 'unattained' for row in group),
                        'undefined_target_N': sum(row['target_status'] == 'undefined_DDS_F1' for row in group),
                        'zero_target_N': sum(row['zero_F1_target'] for row in group),
                        'DDS_all_F1': distribution(row['DDS_F1'] for row in group),
                        'DDS_all_normalized_bytes': distribution(row['DDS_normalized_bytes'] for row in group),
                        'paired_DDS_F1': distribution(row['DDS_F1'] for row in pairs),
                        'paired_static_F1': distribution(row['static_F1'] for row in pairs),
                        'paired_DDS_normalized_bytes': distribution(row['DDS_normalized_bytes'] for row in pairs),
                        'paired_static_normalized_bytes': distribution(row['static_normalized_bytes'] for row in pairs),
                        'per_clip_byte_saving_at_target': distribution(row['byte_saving_at_DDS_target'] for row in pairs),
                        'positive_saving_N': sum(row['byte_saving_at_DDS_target'] > 0 for row in pairs),
                        'negative_saving_N': sum(row['byte_saving_at_DDS_target'] < 0 for row in pairs)}
    return result


def write_csv(path, rows):
    if not rows:
        return
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(key for row in rows for key in row)))
        writer.writeheader()
        writer.writerows(rows)


def draw(rows, prefix='static_comparison', partial=False):
    os.environ.setdefault('MPLCONFIGDIR', str(root / '.uv-cache/matplotlib'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse
    import numpy as np
    plt.rcParams.update({'pdf.fonttype': 42, 'svg.fonttype': 'none', 'font.size': 9})
    fig, axes = plt.subplots(1, 3, figsize=(14, 6.2), sharey=True)
    fig.subplots_adjust(bottom=.32, top=.84, left=.055, right=.98, wspace=.16)
    for ax, genre in zip(axes, ['Traffic', 'Dashcam', 'Drone']):
        group = [row for row in rows if row['genre'] == genre]
        pairs = [row for row in group if row['target_status'] == 'matched']
        for row in pairs:
            ax.plot([row['DDS_normalized_bytes'], row['static_normalized_bytes']],
                    [row['DDS_F1'], row['static_F1']], color='#64748b', alpha=.16, lw=.6)
        for method, color, marker in [('DDS', '#1263A0', 'o'), ('static', '#B4521E', 's')]:
            if not pairs:
                continue
            xs = [row[method + '_normalized_bytes'] for row in pairs]
            ys = [row[method + '_F1'] for row in pairs]
            ax.scatter(xs, ys, c=color, marker=marker, s=17, alpha=.35)
            ax.scatter(statistics.mean(xs), statistics.mean(ys), c=color, marker=marker, s=65,
                       label=('DDS' if method == 'DDS' else 'Best static at target') + ' (n=' + str(len(pairs)) + ')')
            if len(pairs) > 1:
                cov = np.cov(np.array([xs, ys]), bias=True)
                values, vectors = np.linalg.eigh(cov)
                values = np.maximum(values, 0)
                angle = math.degrees(math.atan2(vectors[1, 1], vectors[0, 1]))
                ax.add_patch(Ellipse((statistics.mean(xs), statistics.mean(ys)), 2 * math.sqrt(values[1]),
                                    2 * math.sqrt(values[0]), angle=angle, color=color, alpha=.13))
        missing = [row for row in group if row['target_status'] == 'unattained']
        if missing:
            ax.scatter([row['DDS_normalized_bytes'] for row in missing], [row['DDS_F1'] for row in missing],
                       marker='*', facecolors='none', edgecolors='#1263A0', s=85,
                       label='DDS; static target unattained (n=' + str(len(missing)) + ')')
        ax.set_title(genre + ': ' + str(len(group)) + ' clips; ' + str(len(pairs)) + ' matched targets')
        ax.set_xlabel('Encoded media bytes / GT encoded bytes')
        ax.set_ylim(-.025, 1.025)
        # Resetting only the lower bound can clip markers when all x values are
        # close together: the original automatic margin then becomes too small
        # relative to the full zero-based axis width.
        right = max((row[key] for row in group for key in ['DDS_normalized_bytes', 'static_normalized_bytes']
                     if row[key] is not None), default=1.)
        ax.set_xlim(0, max(right * 1.10, .05))
        ax.grid(alpha=.2)
        if pairs or missing:
            ax.legend(loc='upper center', bbox_to_anchor=(.5, -.20), fontsize=7, frameon=False)
    axes[0].set_ylabel('F1 against original-quality model output')
    heading = ('Partial preview (' + str(len(rows)) + '/29 clips): ' if partial else 'Changed-data reproduction: ') + 'DDS vs best measured static configuration'
    fig.suptitle(heading + '\n24 configurations; per-clip F1 target equals DDS', fontsize=12)
    fig.text(.055, .055, 'Means and population 1-sigma ellipses use the same matched clips for both methods. All clips remain in CSV, including unattained/undefined targets.\n'
             'Static selection has full-clip hindsight. This is the user-approved replacement comparison, not the original AWStream Figure 9 or a 55% reproduction claim.', fontsize=8)
    for suffix in ['png', 'pdf', 'svg']:
        fig.savefig(root / (prefix + '.' + suffix), dpi=180)
    plt.close(fig)


def export(full=False, preview_plot=False):
    decisions = json.loads((root / 'decisions.json').read_text())
    if decisions.get('main_comparison', {}).get('status') != 'user_confirmed':
        raise RuntimeError('Main comparison decision is not confirmed')
    checked = audit(verify_inputs=full, include_static=True, check_native=False, progress_file='static_profile_audit.json')
    rows, points = comparison_rows(checked['static_profile_rows'])
    complete = checked['status'] == 'all_profiles_validated' and len(rows) == 29 and len(points) == 29 * 24
    result = {'status': 'validated_complete_main_comparison' if complete else 'incomplete',
              'checked_utc': datetime.now(timezone.utc).isoformat(), 'scope': decisions['main_comparison']['scope'],
              'main_decision': decisions['main_comparison'], 'decision_file_sha256': sha(root / 'decisions.json'),
              'generator_sha256': sha(Path(__file__)), 'audit_generator_sha256': checked['generator_sha256'],
              'counts': checked['counts'], 'summary': summarize(rows), 'rows': rows,
              'curve_point_count': len(points), 'input_files_rehashed': full,
              'missing_policy': 'Null for unattained/undefined targets; no interpolation or inferred infinite/100% gains. No clip exclusion.',
              'plot_cohort': 'Both means/ellipses use identical matched pairs; unmatched DDS points and undefined counts are separate.'}
    prefix = 'static_comparison' if full and complete else 'static_comparison_preview'
    (root / (prefix + '.json')).write_text(json.dumps(result, indent=2) + '\n')
    write_csv(root / (prefix + '.csv'), rows)
    write_csv(root / (prefix + '_quality_points.csv'), points)
    if preview_plot and not full:
        draw(rows, prefix=prefix, partial=True)
    if full:
        if not complete:
            raise RuntimeError('All7/9/13 clips and696 real quality points are required for the final main report')
        draw(rows)
        lines = ['# 變更資料DDS主比較實測', '', '此為本人確認的替代比較：全部24組品質曲線，加上達到每片DDS目標F1時bytes最少的靜態點。不是原版AWStream Figure9，未要求或宣稱重現55%。', '',
                 '同一固定官方預訓練模型，未微調；vehicle／persons群組及IoU .3、GT conf .3、prediction conf .5、max area .04沿用已記錄設定。GT為原畫質模型參考，不是人工標註。所有來源差異、FPS未知與有效GT數量保留。', '',
                 '| 類別 | 完成片數 | 有靜態點達標 | 未達標 | DDS F1未定義 | DDS全體F1平均 |', '|---|---:|---:|---:|---:|---:|']
        for genre, group in result['summary'].items():
            mean = group['DDS_all_F1']['mean']
            lines.append('| %s | %d/%d | %d | %d | %d | %s |' % (genre, group['measured_N'], group['expected_N'], group['matched_N'], group['unattained_N'], group['undefined_target_N'], 'NA' if mean is None else '%.6f' % mean))
        lines.extend(['', '靜態選擇看得到同片完整結果，對基準有利。只在實測24點中選取，精確F1比較不使用三位小數近似。缺值保留，不以0或無限大代入；零F1目標另有標記。圖中兩方法均值及1σ只用同一批達標配對，未達標DDS仍顯示，所有影片與696品質點均在CSV／JSON。', '',
                      '[主比較圖PDF](static_comparison.pdf)、[逐片CSV](static_comparison.csv)、[全部696品質點](static_comparison_quality_points.csv)、[完整JSON含mean／1σ與hash](static_comparison.json)。', '',
                      '逐片品質圖及原始命令、來源、模型、環境、輸出hash與log見EXPERIMENT_LOG.md及各trial。AWStream原生segment replay另存補充圖，不能和本表靜態基準混稱。'])
        (root / 'STATIC_COMPARISON_REPORT.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps({'status': result['status'], 'measured_clips': len(rows), 'curve_points': len(points),
                      'summary': result['summary']}, indent=2), flush=True)
    return result


def wait_and_export():
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    trial = root / 'results' / ('main_static_report_' + stamp)
    trial.mkdir(parents=True)
    lock = (root / '.main_static_report.lock').open('w')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    record = {'status': 'waiting_for_all_29_profiles', 'started_utc': datetime.now(timezone.utc).isoformat(),
              'generator_sha256_at_launch': sha(Path(__file__)), 'pid': os.getpid()}
    def save():
        text = json.dumps(record, indent=2) + '\n'
        (trial / 'run_record.json').write_text(text)
        (root / 'main_static_report_progress.json').write_text(text)
    save()
    try:
        deadline = time.monotonic() + 96 * 3600
        while True:
            if time.monotonic() > deadline:
                raise RuntimeError('Bounded profile observation expired; inspect existing jobs rather than restart them')
            pending = []
            try:
                for clip in expected_clips():
                    file = root / 'results' / clip['profile'] / 'run_record.json'
                    source = json.loads(file.read_text()) if file.exists() else {}
                    if source.get('status') == 'failed':
                        raise RuntimeError('A required profile failed: ' + clip['profile'])
                    if source.get('status') != 'validated' or 'ended_utc' not in source:
                        pending.append(clip['profile'])
                producer = json.loads((root / 'full_pipeline_progress.json').read_text())
            except json.JSONDecodeError:
                time.sleep(.2)
                continue
            if not pending:
                break
            if producer['status'] == 'failed':
                raise RuntimeError('The producer failed before completing the primary profiles')
            record['pending_profiles'] = pending
            save()
            time.sleep(10)
        record['status'] = 'auditing_actual_inputs_and_exporting'
        save()
        result = export(full=True)
        record.update(status=result['status'], final_artifact_sha256=sha(root / 'static_comparison.json'))
    except Exception as error:
        record.update(status='failed', error=repr(error))
        raise
    finally:
        record['ended_utc'] = datetime.now(timezone.utc).isoformat()
        save()
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--export', action='store_true')
    parser.add_argument('--wait', action='store_true')
    parser.add_argument('--preview-plot', action='store_true')
    args = parser.parse_args()
    wait_and_export() if args.wait else export(full=args.export, preview_plot=args.preview_plot)
