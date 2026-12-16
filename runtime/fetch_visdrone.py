"""Fetch the officially linked VID test-dev archive and record its integrity/catalog."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parent
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
trial = root / 'results' / ('visdrone_download_' + stamp)
trial.mkdir(parents=True)
url = 'https://drive.google.com/uc?id=1-BEq--FcjshTF1UwUabby_LHhYj41os5'
archive = root / 'downloads/VisDrone-VID-test-dev.zip'
command = ['timeout', '7200s', sys.executable, '-m', 'gdown', url,
           '-O', str(archive), '--no-cookies', '--continue']
record = {'started_utc': datetime.now(timezone.utc).isoformat(), 'status': 'running',
    'official_index': 'https://github.com/VisDrone/VisDrone-Dataset', 'url': url,
    'official_index_local_sha256': hashlib.sha256((root / 'downloads/visdrone_README.md').read_bytes()).hexdigest(),
    'command': command, 'gdown': importlib.metadata.version('gdown'), 'python': sys.version,
    'selection_protocol_sha256': hashlib.sha256((root / 'CHANGED_DATA_PROTOCOL.md').read_bytes()).hexdigest(),
    'purpose': 'User-authorized replacement Drone sequences; not an asserted mapping to the authors 13 aliases'}
path = trial / 'run_record.json'
def save():
    path.write_text(json.dumps(record, indent=2) + '\n')
save()
try:
    with (trial / 'download.log').open('w') as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    record['returncode'] = result.returncode
    if result.returncode:
        raise RuntimeError('Official VisDrone download failed; inspect download.log')
    with archive.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    with zipfile.ZipFile(archive) as bundle:
        bad = bundle.testzip()
        if bad:
            raise RuntimeError('Archive CRC failed: ' + bad)
        names = bundle.namelist()
        sequences = {}
        for name in names:
            parts = Path(name).parts
            if 'sequences' in parts and name.lower().endswith(('.jpg', '.jpeg', '.png')):
                sequence = parts[parts.index('sequences') + 1]
                sequences[sequence] = sequences.get(sequence, 0) + 1
        if not sequences:
            raise RuntimeError('No video sequences found; verify archive type')
    record.update(status='download_validated', bytes=archive.stat().st_size, sha256=digest,
                  archive_crc_ok=True, sequences=dict(sorted(sequences.items())), members=len(names))
except Exception as error:
    record.update(status='failed', error=repr(error))
    raise
finally:
    record['ended_utc'] = datetime.now(timezone.utc).isoformat()
    save()
    (root / 'visdrone_download.json').write_text(path.read_text())
    print(path, flush=True)
