"""Re-extract a documented original-source clip without overwriting author PNGs."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('video_id')
parser.add_argument('--kind', choices=['dashcam', 'trafficcam'], required=True)
args = parser.parse_args()
if not re.fullmatch(r'[A-Za-z0-9_-]{11}', args.video_id):
    parser.error('Invalid original video ID')
download_file = root / ('source_download_' + args.video_id + '.json')
download = json.loads(download_file.read_text())
if download['status'] != 'download_validated':
    raise RuntimeError('A validated source download is required')
video = root / download['output']
with video.open('rb') as stream:
    if hashlib.file_digest(stream, 'sha256').hexdigest() != download['sha256']:
        raise RuntimeError('Original source video changed')
metadata_file = video.parent / (args.video_id + '.info.json')
metadata = json.loads(metadata_file.read_text())
if metadata.get('is_live'):
    raise RuntimeError('Current live footage cannot stand in for the historical paper capture')
author_row = next(line for line in (root / 'upstream/README.md').read_text().splitlines()
                  if download['source_url'] in line)
columns = [column.strip() for column in author_row.strip().strip('|').split('|')]
if columns[2] != args.kind or columns[4]:
    raise RuntimeError('Video genre/filter differs from author source listing')
name = 'author_%s_%s_1fps' % (args.kind, args.video_id)
dataset = root / 'author-data' / name
manifest_file = dataset / 'source_manifest.json'
if manifest_file.exists():
    raise RuntimeError('Preserve this extraction; use a distinct dataset name for a retry')
frames_dir = dataset / 'src'
frames_dir.mkdir(parents=True, exist_ok=True)
seconds = min(600, math.floor(float(download['ffprobe']['format']['duration'])))
command = ['timeout', '1800s', '/usr/bin/ffmpeg', '-nostdin', '-n', '-hide_banner',
    '-loglevel', 'warning', '-i', str(video), '-t', str(seconds), '-vf', 'fps=1',
    '-frames:v', str(seconds), '-pix_fmt', 'rgb24', '-start_number', '0', str(frames_dir / '%010d.png')]
record = {'status': 'running', 'started_utc': datetime.now(timezone.utc).isoformat(),
    'dataset_name': name, 'source_url': download['source_url'], 'source_kind': args.kind,
    'provenance_kind': 'Re-extraction from an author-listed original source retrieved in 2026; not canonical author-provided PNGs',
    'input_video_sha256': download['sha256'],
    'download_record_sha256': hashlib.sha256(download_file.read_bytes()).hexdigest(),
    'source_metadata_sha256': hashlib.sha256(metadata_file.read_bytes()).hexdigest(),
    'source_metadata': {key: metadata.get(key) for key in ['id', 'title', 'duration', 'upload_date', 'is_live', 'was_live', 'live_status', 'format_id', 'vcodec']},
    'command': command, 'sampling_fps': 1, 'requested_seconds': seconds,
    'source_resolution': download['ffprobe']['streams'][0],
    'ffmpeg_version': subprocess.check_output(['/usr/bin/ffmpeg', '-version'], text=True).splitlines()[0]}
def save():
    manifest_file.write_text(json.dumps(record, indent=2) + '\n')
save()
try:
    with (dataset / 'extraction.log').open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    record['returncode'] = result.returncode
    if result.returncode:
        raise RuntimeError('Frame extraction failed; preserve extraction.log')
    files = sorted(frames_dir.glob('*.png'))
    if len(files) != seconds:
        raise RuntimeError('Unexpected extracted frame count')
    frames = []
    dimensions = set()
    for index, frame in enumerate(files):
        if frame.name != '%010d.png' % index:
            raise RuntimeError('Non-contiguous frame sequence')
        with frame.open('rb') as stream:
            header = stream.read(24)
            if header[:8] != b'\x89PNG\r\n\x1a\n':
                raise RuntimeError('Invalid PNG output')
            dimensions.add(struct.unpack('>II', header[16:24]))
            stream.seek(0)
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        frames.append({'frame': frame.name, 'sha256': digest, 'bytes': frame.stat().st_size})
    expected = download['ffprobe']['streams'][0]
    if dimensions != {(expected['width'], expected['height'])}:
        raise RuntimeError('Unexpected extracted image dimensions')
    record.update(status='validated', frame_count=len(frames), frames=frames,
                  total_png_bytes=sum(frame['bytes'] for frame in frames), dimensions=sorted(dimensions))
except Exception as error:
    record.update(status='failed', error=repr(error))
    raise
finally:
    record['ended_utc'] = datetime.now(timezone.utc).isoformat()
    save()
    (root / ('derived_' + args.video_id + '_manifest.json')).write_text(manifest_file.read_text())
    print(manifest_file, flush=True)
