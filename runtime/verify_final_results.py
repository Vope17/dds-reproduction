"""Read-only numerical acceptance of the authorized changed-data reproduction."""
import ast
import copy
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import statistics
import subprocess
import sys

from finalize_comparison import audit, author_namespace, sha
from finalize_static_comparison import comparison_rows, summarize

root = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def check_csv(file, rows):
    with file.open() as stream:
        reader = csv.DictReader(stream)
        actual = list(reader)
        fields = list(dict.fromkeys(key for row in rows for key in row))
        require(reader.fieldnames == fields, 'CSV header differs: ' + file.name)
    require(len(actual) == len(rows), 'CSV row count differs: ' + file.name)
    for written, row in zip(actual, rows):
        require(written == {key: '' if row.get(key) is None else str(row[key]) for key in fields},
                'CSV values differ: ' + file.name)


def count_namespace(workspace, record):
    namespace = author_namespace(workspace, record)
    function = next(node for node in ast.parse((workspace / 'examine.py').read_text()).body
                    if isinstance(node, ast.FunctionDef) and node.name == 'eval')
    function = copy.deepcopy(function)
    # Matching/counting statements stay unchanged; unused segment ratios may be 0/0.
    require(isinstance(function.body[-1], ast.Return), 'Unexpected author evaluator structure')
    function.body[-1] = ast.Return(value=ast.Tuple(elts=[ast.Name(id=name, ctx=ast.Load())
        for name in ['tp', 'fp', 'fn', 'count']], ctx=ast.Load()))
    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    exec(compile(module, str(workspace / 'examine.py'), 'exec'), namespace)
    return namespace


def main():
    folder = root / 'results' / ('final_acceptance_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    folder.mkdir(parents=True)
    receipt = {'status': 'verifying', 'started_utc': datetime.now(timezone.utc).isoformat(),
               'command': [sys.executable, *sys.argv], 'python_version': sys.version,
               'generator_sha256': sha(Path(__file__)), 'checks': []}

    def save():
        text = json.dumps(receipt, indent=2) + '\n'
        (folder / 'run_record.json').write_text(text)
        (root / 'final_acceptance.json').write_text(text)

    def passed(name):
        receipt['checks'].append(name)
        save()
        print(name, flush=True)

    save()
    try:
        checked = audit(verify_inputs=True, include_static=True, check_native=True,
                        progress_file='final_acceptance_input_audit.json')
        require(checked['status'] == 'all_changed_data_measurements_validated', 'Full29 measurements missing')
        rows, points = comparison_rows(checked['static_profile_rows'])
        require(len(rows) == 29 and len(points) == 696 and sum(row['frames'] for row in rows) == 7232,
                'The fixed full scope differs')
        main_report = json.loads((root / 'static_comparison.json').read_text())
        native_report = json.loads((root / 'changed_data_comparison.json').read_text())
        require(main_report['rows'] == rows and main_report['summary'] == summarize(rows), 'Main values differ from raw outputs')
        require(native_report['paired_rows'] == checked['paired_rows'], 'Native values differ from raw receiver logs')
        for genre in ['Traffic', 'Dashcam', 'Drone']:
            subset = [row for row in checked['paired_rows'] if row['genre'] == genre]
            for method in ['DDS', 'AWStream']:
                valid = [row for row in subset if row[method + '_F1'] is not None]
                xs = [row[method + '_normalized_bytes'] for row in valid]
                ys = [row[method + '_F1'] for row in valid]
                expected = {'N': len(valid), 'undefined_N': len(subset) - len(valid),
                            'mean_normalized_bytes': statistics.mean(xs), 'std_normalized_bytes_population': statistics.pstdev(xs),
                            'mean_F1': statistics.mean(ys), 'std_F1_population': statistics.pstdev(ys)}
                require(native_report['summary'][genre][method] == expected, 'Native aggregate statistics differ')
        check_csv(root / 'static_comparison.csv', rows)
        check_csv(root / 'static_comparison_quality_points.csv', points)
        check_csv(root / 'changed_data_comparison.csv', checked['paired_rows'])
        passed('29 source datasets/7232 actual PNGs, model/output hashes,696 exact quality points and29 native receiver cycles verified')

        revision = json.loads((root / 'final_report_revision_progress.json').read_text())
        require(revision['status'] == 'fresh_final_report_ready_for_visual_review', 'Fresh main revision is incomplete')
        revision_folder = next(path.parent for path in (root / 'results').glob('main_report_revision_*/run_record.json')
            if json.loads(path.read_text())['started_utc'] == revision['started_utc'])
        initial = revision_folder / 'initial_export'
        for name, digest in revision['final_artifact_sha256'].items():
            require(sha(root / name) == digest, 'Main revised artifact changed: ' + name)
        for name, digest in revision['initial_export_sha256'].items():
            require(sha(initial / name) == digest, 'Archived initial artifact changed: ' + name)
        for name in ['static_comparison.csv', 'static_comparison_quality_points.csv']:
            require(sha(root / name) == sha(initial / name), 'Plot revision changed numerical data')
        require(main_report['generator_sha256'] == sha(root / 'finalize_static_comparison.py'), 'Main renderer source changed')
        old_helper = root / 'results/runtime_helper_versions' / main_report['audit_generator_sha256'] / 'finalize_comparison.py'
        require(sha(old_helper) == main_report['audit_generator_sha256'], 'Main metric-helper source archive missing')
        old_functions = {node.name: ast.dump(node) for node in ast.parse(old_helper.read_text()).body if isinstance(node, ast.FunctionDef)}
        live_functions = {node.name: ast.dump(node) for node in ast.parse((root / 'finalize_comparison.py').read_text()).body if isinstance(node, ast.FunctionDef)}
        for name in ['sha', 'expected_clips', 'author_namespace', 'dds_evaluation', 'quality_evaluations', 'verified_native', 'audit']:
            require(old_functions[name] == live_functions[name], 'Metric logic changed during native layout revision: ' + name)
        passed('Fresh main revision/source lineage and archived original are intact; both numerical CSVs are byte-identical')

        analyses = [('quality_profile306_analysis.json', 'tf210_quality_profile306'),
                    ('quality_profile_trafficcam2_60_analysis.json', 'tf210_quality_profile_trafficcam2_60')]
        for name in ['cdnet_quality_summary.json', 'dashcam_quality_summary.json', 'drone_quality_summary.json']:
            summary = json.loads((root / name).read_text())
            analyses.extend((row['analysis_file'], row['profile_trial']) for row in summary['rows'])
        by_profile = {row['profile']: row for row in rows}
        curve_artifacts = {}
        for name, trial in analyses:
            analysis = json.loads((root / name).read_text())
            require(analysis['generator_sha256'] == sha(root / 'analyze_quality_profile.py'), 'Curve generator is outdated')
            require(analysis['run_record_sha256'] == sha(root / 'results' / trial / 'run_record.json'), 'Curve input record differs')
            require(analysis['author_eval_sha256'] == by_profile[trial]['evaluator_sha256'], 'Curve evaluator differs')
            measured = {row['method']: row for row in analysis['measurements']}
            for point in (point for point in points if point['profile_record_sha256'] == by_profile[trial]['profile_record_sha256']):
                value = measured[point['method']]
                require(value['total_bytes'] == point['total_bytes'] and value['evaluation_pred_0.5']['F1_exact'] == point['F1'],
                        'Per-clip curve differs from the main table')
            chosen = analysis['minimum_static_bytes_with_F1_at_least_DDS']
            require((chosen['method'] if chosen else None) == by_profile[trial]['static_method'], 'Per-clip static selection differs')
            prefix = name.removesuffix('_analysis.json')
            for file in [name] + [prefix + '.' + ext for ext in ['png', 'pdf', 'svg', 'csv']]:
                curve_artifacts[file] = sha(root / file)
        require(len(analyses) == 29, 'All29 quality curves are required')
        receipt['quality_curve_artifact_sha256'] = curve_artifacts
        passed('All29 per-clip analyses and PNG/PDF/SVG/CSV curves agree with the696-point main table')

        build_hash = sha(root / 'awstream_build.json')
        build = json.loads((root / 'awstream_build.json').read_text())
        require(sha(root / 'awstream-build/runtime/Cargo.lock') == build['cargo_lock_sha256'], 'Native dependency lock changed')
        require(sha(root / 'awstream_runtime_instrumentation.patch') == build['instrumentation_patch_sha256'], 'Native instrumentation changed')
        integrity = json.loads((root / 'awstream_source_integrity.json').read_text())
        for item in integrity['files']:
            require(sha(root / 'awstream-upstream/runtime/src' / item['file']) == item['sha256'] ==
                    sha(root / 'awstream-build/runtime/src' / item['file']), 'Native controller/core source changed')
        segments_checked = 0
        for row in checked['paired_rows']:
            replay_path = root / row['native_record']
            replay = json.loads(replay_path.read_text())
            require(replay['build_record_sha256'] == build_hash, 'Native build record differs')
            for name, digest in replay['binary_sha256'].items():
                require(sha(root / 'awstream-build/target/release' / name) == digest, 'Native binary changed')
            profile = root / 'results' / row['profile']
            inputs = json.loads((profile / 'awstream-inputs/manifest.json').read_text())
            for name, digest in inputs['csv_sha256'].items():
                require(sha(profile / 'awstream-inputs' / name) == digest == sha(replay_path.parent / name), 'Native CSV trace changed')
            record = json.loads((profile / 'run_record.json').read_text())
            workspace = profile / 'workspace'
            ns = count_namespace(workspace, record)
            gt_name = next(item['method'] for item in record['measurements'] if item['method'].endswith('_gt'))
            _, gt = ns['parse'](str(workspace / 'results' / gt_name), True)
            cache, counts = {}, [0, 0, 0]
            for event in replay['receiver_events']:
                method = event['method']
                if method not in cache:
                    _, cache[method] = ns['parse'](str(workspace / 'results' / method), False)
                start, end = event['original_frame_interval']
                local_gt = {i: gt[frame] for i, frame in enumerate(range(start, end))}
                local_pred = {i: cache[method][frame] for i, frame in enumerate(range(start, end))}
                actual = list(ns['eval'](end-start-1, local_pred, local_gt, .3, .5, .04, .04)[:3])
                require(actual == event['TP_FP_FN'], 'Selected native segment counts differ from actual detections')
                counts = [left + right for left, right in zip(counts, actual)]
                segments_checked += 1
            require(counts == [replay['measurement'][key] for key in ['TP', 'FP', 'FN']], 'Native full-cycle counts differ')
        receipt['native_selected_segments_recomputed'] = segments_checked
        passed('Native binaries, seven unmodified core files and selected-segment TP/FP/FN verified against actual detector outputs')

        pipeline = json.loads((root / 'full_pipeline_progress.json').read_text())
        require(pipeline['status'] == 'measurements_and_supplementary_artifacts_finished', 'Full pipeline did not finish')
        require([step['name'] for step in pipeline['steps']] == ['dashcam_gpu', 'traffic_analysis', 'dashcam_analysis',
                'native_dashcam_supplement', 'paired_artifact_audit'], 'An expected pipeline phase is missing')
        pipeline_folder = next(path.parent for path in (root / 'results').glob('full_pipeline_*/run_record.json')
            if json.loads(path.read_text())['started_utc'] == pipeline['started_utc'])
        for step in pipeline['steps']:
            require(step['returncode'] == 0 and sha(pipeline_folder / (step['name'] + '.log')) == step['log_sha256'],
                    'Pipeline phase failed or its raw log changed')
        passed('All five full-pipeline phases ended successfully and their original logs match their recorded hashes')

        for script, extra in [('audit_trial_settings.py', ['--require-complete']), ('audit_protocol_settings.py', [])]:
            command = [str(root / '.venv-tf210/bin/python'), str(root / script), *extra]
            log_file = folder / (script + '.log')
            with log_file.open('w') as log:
                result = subprocess.run(command, cwd=root, stdout=log, stderr=subprocess.STDOUT)
            require(result.returncode == 0, 'Final settings check failed: ' + script)
        receipt.update(status='validated_numerical_results', main_summary=summarize(rows),
                       source_audit_sha256=sha(root / 'final_acceptance_input_audit.json'),
                       formal_artifact_sha256={name: sha(root / name) for name in
                           ['static_comparison.' + ext for ext in ['json', 'csv', 'png', 'pdf', 'svg']] +
                           ['static_comparison_quality_points.csv'] + ['changed_data_comparison.' + ext for ext in ['json', 'csv', 'png', 'pdf', 'svg']]},
                       visual_review='pending', scope='Full authorized changed-data reproduction; not an exact original-data Figure9 or55% claim')
        passed('All29 basic protocols and all29 cached/profile parameter/source settings passed current-file checks')
    except Exception as error:
        receipt.update(status='failed', error=repr(error))
        raise
    finally:
        receipt['ended_utc'] = datetime.now(timezone.utc).isoformat()
        save()
        print(folder / 'run_record.json', flush=True)


if __name__ == '__main__':
    main()
