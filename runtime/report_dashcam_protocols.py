"""Snapshot real Dashcam protocol outcomes while preserving all nine planned sources."""
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
from finalize_comparison import MODEL, dds_evaluation, sha

root = Path(__file__).resolve().parent
catalog_file = root / 'derived_dashcam_manifest.json'
catalog = json.loads(catalog_file.read_text())
if catalog['status'] != 'validated' or len(catalog['datasets']) != 9:
    raise RuntimeError('All nine fixed source datasets must be available')
model_file = root / 'models/faster_rcnn_resnet101_coco_2018_01_28/frozen_inference_graph.pb'
if sha(model_file) != MODEL:
    raise RuntimeError('The fixed pretrained model file changed')
rows = []
for dataset in catalog['datasets']:
    folder = root / 'results' / dataset['protocol_trial']
    file = folder / 'run_record.json'
    try:
        record = json.loads(file.read_text()) if file.exists() else {'status': 'not_started'}
    except json.JSONDecodeError:
        record = {'status': 'snapshot_being_written'}
    profile_file = root / 'results' / dataset['profile_trial'] / 'run_record.json'
    try:
        profile_state = json.loads(profile_file.read_text())['status'] if profile_file.exists() else 'not_started'
    except json.JSONDecodeError:
        profile_state = 'snapshot_being_written'
    row = {'sequence_id': dataset['sequence_id'], 'frames': dataset['frames'],
           'dimensions': dataset['dimensions'], 'protocol_status': record['status'], 'profile_status': profile_state,
           'GT_bytes': None, 'MPEG_QP36_bytes': None, 'MPEG_QP36_F1_rounded': None,
           'MPEG_QP26_bytes': None, 'MPEG_QP26_F1_rounded': None,
           'DDS_bytes': None, 'DDS_second_phase_bytes': None, 'DDS_F1_exact': None,
           'eligible_GT_boxes': None, 'run_record': str(file.relative_to(root)), 'run_record_sha256': None}
    if record['status'] == 'validated':
        if record['frames'] != dataset['frames'] or record['source_provenance_sha256'] != dataset['source_manifest_sha256'] or record['model_sha256'] != MODEL:
            raise RuntimeError('Protocol differs from its frozen input/model')
        if record['gpu_devices_created'] != 4 or len(record['measurements']) != 4:
            raise RuntimeError('A complete four-method GPU protocol is required')
        for item in record['measurements']:
            if item['frame_count'] != dataset['frames'] or sha(folder / 'workspace/results' / item['method']) != item['output_sha256']:
                raise RuntimeError('Protocol output frame coverage/hash changed')
        gt, dds, f1, counts, reference = dds_evaluation(folder / 'workspace', record)
        row.update(GT_bytes=gt['total_bytes'], DDS_bytes=dds['total_bytes'], DDS_second_phase_bytes=dds['second_phase_bytes'],
                   DDS_F1_exact=f1, eligible_GT_boxes=reference['eligible_GT_boxes'], run_record_sha256=sha(file))
        for qp in [26, 36]:
            item = next(item for item in record['measurements'] if item['method'].endswith('_mpeg_0.8_' + str(qp)))
            row['MPEG_QP%d_bytes' % qp] = item['total_bytes']
            row['MPEG_QP%d_F1_rounded' % qp] = item['F1_from_author_examine']
    rows.append(row)
result = {'generated_utc': datetime.now(timezone.utc).isoformat(), 'expected_clips': 9,
          'completed_protocols': sum(row['protocol_status'] == 'validated' for row in rows),
          'completed_24_config_profiles': sum(row['profile_status'] == 'validated' for row in rows),
          'model_sha256': MODEL, 'catalog_sha256': sha(catalog_file), 'generator_sha256': sha(Path(__file__)),
          'scope': 'Protocol progress only. Fixed QP26/QP36 points are not the approved best-of-24 main baseline. No training or weight updates are scheduled.',
          'rows': rows}
(root / 'dashcam_protocol_summary.json').write_text(json.dumps(result, indent=2) + '\n')
with (root / 'dashcam_protocol_summary.csv').open('w', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
lines = ['# Dashcam基本流程進度', '', '使用固定預訓練模型做推論，未訓練／微調。九段來源全部保留；以下僅基本GT／MPEG／DDS流程，主比較仍需各24組品質設定。', '',
         '| 來源ID | 基本流程 | 24組掃描 | DDS bytes | DDS精確F1 | 有效GT框 |', '|---|---|---|---:|---:|---:|']
for row in rows:
    value = lambda key: '—' if row[key] is None else ('%.6f' % row[key] if key == 'DDS_F1_exact' else str(row[key]))
    lines.append('| %s | %s | %s | %s | %s | %s |' % (row['sequence_id'], row['protocol_status'], row['profile_status'], value('DDS_bytes'), value('DDS_F1_exact'), value('eligible_GT_boxes')))
lines += ['', 'F1沿用作者examine：vehicle、IoU .3、GT confidence .3、prediction confidence .5、max area .04，不混用protocol.log的inline F1。bytes是編碼媒體大小，不是實體Mbps。', '',
          '[CSV](dashcam_protocol_summary.csv)／[JSON含來源、模型及輸出紀錄hash](dashcam_protocol_summary.json)。此快照的running只代表run record狀態；實際程序存活另由runtime_status.py核對。']
(root / 'DASHCAM_PROTOCOL_PROGRESS.md').write_text('\n'.join(lines) + '\n')
print(result['completed_protocols'], '/9 protocols;', result['completed_24_config_profiles'], '/9 quality profiles; fixed model verified')
