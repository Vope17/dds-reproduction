"""Record availability checks for original URLs explicitly listed by DDS authors."""
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--all', action='store_true', help='Check every unfiltered author-listed source')
parser.add_argument('--reuse-record', help='Reuse explicitly timestamped prior availability checks')
args = parser.parse_args()
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
trial = root / 'results' / ('author_video_availability_' + stamp)
if (trial / 'run_record.json').exists():
    raise SystemExit('Availability record already exists; preserve it before a separately named retry')
trial.mkdir(parents=True, exist_ok=True)
readme = root / 'upstream/README.md'
listed = []
for line in readme.read_text().splitlines():
    if 'youtube.com/watch' not in line:
        continue
    columns = [column.strip() for column in line.strip().strip('|').split('|')]
    match = re.search(r'https://www.youtube.com/watch\?v=[A-Za-z0-9_-]+', line)
    if match and len(columns) >= 5:
        listed.append({'type': columns[2], 'url': match.group(0), 'author_filter_reason': columns[4]})
retained = [row for row in listed if not row['author_filter_reason']]
traffic = [row for row in retained if row['type'] == 'trafficcam']
dashcam = [row for row in retained if row['type'] == 'dashcam']
selected = retained if args.all else dashcam[:1] + traffic[:2]
tool = root / 'downloads/yt-dlp'
record = {
    'started_utc': datetime.now(timezone.utc).isoformat(), 'status': 'running',
    'purpose': 'Metadata/format availability of author original videos; not a replacement dataset or completed download',
    'source_readme_sha256': hashlib.sha256(readme.read_bytes()).hexdigest(),
    'source_commit': '1bf6dae64f65b91606321ae7b60c1ce7abb849a1',
    'listed_sources': listed, 'author_unfiltered_counts': {
        'trafficcam': len(traffic), 'dashcam': len(dashcam)},
    'yt_dlp_version': subprocess.check_output([sys.executable, str(tool), '--version'], text=True).strip(),
    'yt_dlp_sha256': hashlib.sha256(tool.read_bytes()).hexdigest(),
    'python': sys.version, 'checks': [],
}
record_path = trial / 'run_record.json'
previous = {}
if args.reuse_record:
    previous = {check['url']: check for check in json.loads((root / args.reuse_record).read_text())['checks']}
    record['reused_record'] = args.reuse_record
def save():
    record_path.write_text(json.dumps(record, indent=2) + '\n')
save()
for source in selected:
    if source['url'] in previous and (previous[source['url']]['returncode'] != 0 or
            'is_live' in previous[source['url']].get('available_metadata', {})):
        record['checks'].append({**previous[source['url']], 'reused_prior_check': True})
        save()
        continue
    video_id = source['url'].split('v=')[1]
    command = ['timeout', '75s', sys.executable, str(tool), '--ignore-config', '--no-cache-dir',
        '--skip-download', '--dump-single-json', '--no-playlist', '--socket-timeout', '15',
        '--retries', '1', '--extractor-retries', '1', '--js-runtimes', 'node', source['url']]
    check = {**source, 'started_utc': datetime.now(timezone.utc).isoformat(), 'command': command}
    with (trial / (video_id + '.log')).open('w') as log:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=log, text=True)
    check.update(returncode=result.returncode, ended_utc=datetime.now(timezone.utc).isoformat(),
        log=video_id + '.log')
    if result.returncode == 0:
        metadata = json.loads(result.stdout)
        check['available_metadata'] = {key: metadata.get(key) for key in
            ['id', 'title', 'duration', 'width', 'height', 'fps', 'webpage_url',
             'is_live', 'was_live', 'live_status', 'upload_date', 'timestamp']}
        check['formats_reported'] = len(metadata.get('formats', []))
    record['checks'].append(check)
    save()
record['status'] = 'availability_checked'
record['ended_utc'] = datetime.now(timezone.utc).isoformat()
save()
(root / ('author_video_catalog.json' if args.all else 'author_video_availability.json')).write_text(record_path.read_text())
print(record_path)
