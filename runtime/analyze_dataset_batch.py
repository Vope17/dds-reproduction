"""Analyze every validated profile in a fixed dataset catalog without outcome filtering."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--catalog', default='derived_visdrone_manifest.json')
parser.add_argument('--trial-prefix', default='tf210_drone')
parser.add_argument('--prefix', default='drone_quality')
parser.add_argument('--expected-count', type=int, default=13)
args = parser.parse_args()
catalog_file = root / args.catalog
catalog = json.loads(catalog_file.read_text())
if catalog['status'] != 'validated' or len(catalog['datasets']) != args.expected_count:
    raise RuntimeError('Entire catalog must be materialized before group analysis')
rows = []
for dataset in catalog['datasets']:
    trial = dataset.get('profile_trial') or args.trial_prefix + '_profile_' + dataset['sequence_id']
    record_file = root / 'results' / trial / 'run_record.json'
    record = json.loads(record_file.read_text())
    if record['status'] != 'validated' or record['frames'] != dataset['frames']:
        raise RuntimeError('Catalog profile is incomplete: ' + trial)
    if record['source_provenance_sha256'] != dataset['source_manifest_sha256']:
        raise RuntimeError('Profile input differs from frozen catalog')
    prefix = args.prefix + '_' + dataset['sequence_id']
    command = [sys.executable, str(root / 'analyze_quality_profile.py'),
               '--record', str(record_file.relative_to(root)), '--trial', trial, '--prefix', prefix]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    analysis_file = root / (prefix + '_analysis.json')
    analysis = json.loads(analysis_file.read_text())
    dds = next(m for m in analysis['measurements'] if '_dds_' in m['method'])
    at_least = analysis['minimum_static_bytes_with_F1_at_least_DDS']
    budget = analysis['best_static_quality_with_bytes_at_most_DDS']
    rows.append({'sequence_id': dataset['sequence_id'], 'source_video': dataset['name'],
                 'frames': dataset['frames'], 'target_label': record.get('target_label', 'vehicle'),
                 'GT_bytes': analysis['normalization_bytes'], 'DDS_bytes': dds['total_bytes'],
                 'DDS_F1': dds['evaluation_pred_0.5']['F1_exact'],
                 'DDS_normalized_bytes': dds['normalized_bytes'],
                 'eligible_GT_boxes': analysis['reference_diagnostics']['eligible_GT_boxes'],
                 'frames_with_eligible_GT': analysis['reference_diagnostics']['frames_with_eligible_GT'],
                 'area_filter_removed_fraction': analysis['reference_diagnostics']['area_filter_removed_fraction'],
                 'static_min_bytes_at_least_DDS_F1': at_least['total_bytes'] if at_least else None,
                 'static_best_F1_at_DDS_budget': budget['evaluation_pred_0.5']['F1_exact'] if budget else None,
                 'profile_trial': trial, 'analysis_file': analysis_file.name,
                 'run_record_sha256': hashlib.sha256(record_file.read_bytes()).hexdigest(),
                 'analysis_sha256': hashlib.sha256(analysis_file.read_bytes()).hexdigest()})

def distribution(key):
    values = [row[key] for row in rows if row[key] is not None]
    return {'N': len(values), 'undefined_N': len(rows) - len(values),
            'mean': statistics.mean(values) if values else None,
            'population_std_1sigma': statistics.pstdev(values) if values else None}

summary = {'status': 'validated', 'scope': 'Changed-data static quality-profile results; native AWStream comparison is recorded separately',
           'catalog_sha256': hashlib.sha256(catalog_file.read_bytes()).hexdigest(),
           'dataset_count': len(rows), 'total_frames': sum(row['frames'] for row in rows),
           'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           'DDS_F1': distribution('DDS_F1'), 'DDS_normalized_bytes': distribution('DDS_normalized_bytes'),
           'clips_with_static_F1_at_least_DDS': sum(row['static_min_bytes_at_least_DDS_F1'] is not None for row in rows),
           'rows': rows}
(root / (args.prefix + '_summary.json')).write_text(json.dumps(summary, indent=2) + '\n')
with (root / (args.prefix + '_summary.csv')).open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print(args.prefix, len(rows), 'clips,', summary['total_frames'], 'frames validated')
