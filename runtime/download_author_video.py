"""Download a bounded original-source clip, retaining provenance before any sampling."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('video_id')
args = parser.parse_args()
if not re.fullmatch(r'[A-Za-z0-9_-]{11}', args.video_id):
    parser.error('Expected a YouTube video ID')
url = 'https://www.youtube.com/watch?v=' + args.video_id
readme = root / 'upstream/README.md'
if url not in readme.read_text():
    parser.error('Only original video URLs explicitly listed by the DDS authors are allowed')
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
trial = root / 'results' / ('source_download_' + args.video_id + '_' + stamp)
trial.mkdir(parents=True)
data = root / 'downloads/author_videos' / args.video_id
data.mkdir(parents=True, exist_ok=True)
tool = root / 'downloads/yt-dlp'
command = ['timeout', '1800s', sys.executable, str(tool), '--ignore-config', '--no-cache-dir',
    '--no-playlist', '--socket-timeout', '20', '--retries', '2', '--extractor-retries', '1',
    '--js-runtimes', 'node', '--abort-on-unavailable-fragments', '--write-info-json',
    '--match-filters', '!is_live',
    '--download-sections', '*0-600', '-f', 'bestvideo/best',
    '-o', str(data / '%(id)s.%(ext)s'), '--print', 'after_move:filepath', url]
record = {'started_utc': datetime.now(timezone.utc).isoformat(), 'status': 'running',
    'source_url': url, 'source_readme_sha256': hashlib.sha256(readme.read_bytes()).hexdigest(),
    'scope': 'Original author-listed video, up to first 600 seconds, best available video; no frame sampling or dataset-alias assignment yet',
    'command': command, 'python': sys.version,
    'yt_dlp_version': subprocess.check_output([sys.executable, str(tool), '--version'], text=True).strip(),
    'yt_dlp_sha256': hashlib.sha256(tool.read_bytes()).hexdigest()}
record_path = trial / 'run_record.json'
def save():
    record_path.write_text(json.dumps(record, indent=2) + '\n')
save()
try:
    with (trial / 'download.log').open('w') as log, (trial / 'download_stdout.txt').open('w') as output:
        result = subprocess.run(command, stdout=output, stderr=log)
    record['returncode'] = result.returncode
    if result.returncode:
        raise RuntimeError('Source download failed; see download.log')
    paths = [Path(line) for line in (trial / 'download_stdout.txt').read_text().splitlines() if Path(line).is_file()]
    if len(paths) != 1:
        raise RuntimeError('Expected one completed video file')
    path = paths[0]
    probe_command = ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=codec_name,width,height,r_frame_rate:format=duration,size', '-of', 'json', str(path)]
    probe = json.loads(subprocess.check_output(probe_command, text=True))
    duration = float(probe['format']['duration'])
    info_file = data / (args.video_id + '.info.json')
    info = json.loads(info_file.read_text())
    expected_duration = min(600, float(info['duration']))
    if not expected_duration - 1 <= duration <= expected_duration + 10 or not probe.get('streams'):
        raise RuntimeError('Unexpected or incomplete output video')
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    record.update(status='download_validated', output=str(path.relative_to(root)),
        bytes=path.stat().st_size, sha256=digest, ffprobe_command=probe_command, ffprobe=probe,
        expected_clip_duration=expected_duration, source_metadata_sha256=hashlib.sha256(info_file.read_bytes()).hexdigest(),
        source_metadata={key: info.get(key) for key in ['id', 'title', 'duration', 'upload_date', 'is_live', 'was_live', 'live_status']},
        ffmpeg_version=subprocess.check_output(['ffmpeg', '-version'], text=True).splitlines()[0])
except Exception as error:
    record.update(status='failed', error=repr(error))
    raise
finally:
    record['ended_utc'] = datetime.now(timezone.utc).isoformat()
    save()
    (root / ('source_download_' + args.video_id + '.json')).write_text(record_path.read_text())
    print(record_path, flush=True)
