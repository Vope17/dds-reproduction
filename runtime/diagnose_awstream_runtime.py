"""Minimal native runtime crash harness; synthetic input, never a model result."""
import argparse
import csv
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--bytes', type=int, default=31595)
parser.add_argument('--build-profile', choices=['debug', 'release'], default='release')
args = parser.parse_args()
build = root / 'awstream-build'
trial = root / 'results' / ('awstream_diagnostic_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
trial.mkdir(parents=True)
setting = build / 'runtime/Setting.toml'
lock = (build / 'runtime/.fixture.lock').open('w')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
previous = setting.read_bytes()
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
for name, rows in {
    'profile.csv': [[args.bytes * 8 / 33, 320, 0, 40, .5]],
    'source.csv': [[320, 0, 40, 1, args.bytes], [320, 0, 40, 2, 0]],
    'stat.csv': [[1, 320, 0, 40, 1, 1, 1]]}.items():
    with (trial / name).open('w', newline='') as stream:
        csv.writer(stream).writerows(rows)
setting.write_text('server = "127.0.0.1"\nport = %d\nprofile_path = "%s"\nsource_path = "%s"\nstat_path = "%s"\n' %
                   (port, trial / 'profile.csv', trial / 'source.csv', trial / 'stat.csv'))
env = {**os.environ, 'RUST_LOG': 'info', 'RUST_BACKTRACE': '1'}
record = {'status': 'running', 'scope': 'Synthetic diagnostic, not model measurements',
          'payload_bytes': args.bytes, 'build_profile': args.build_profile, 'duration_seconds': 2,
          'build_record_sha256': hashlib.sha256((root / 'awstream_build.json').read_bytes()).hexdigest(),
          'binary_sha256': {name: hashlib.sha256((build / 'target' / args.build_profile / name).read_bytes()).hexdigest()
                            for name in ['server', 'client']}}
server = client = None
try:
    with (trial / 'server.log').open('w') as server_log, (trial / 'client.log').open('w') as client_log:
        server = subprocess.Popen([str(build / 'target' / args.build_profile / 'server')], cwd=build / 'runtime',
                                  env=env, stdout=server_log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 3
        while not any(row.split()[1] == '0100007F:%04X' % port and row.split()[3] == '0A'
                      for row in Path('/proc/net/tcp').read_text().splitlines()[1:]):
            if time.monotonic() > deadline or server.poll() is not None:
                raise RuntimeError('Listener did not start')
            time.sleep(.02)
        client = subprocess.Popen([str(build / 'target' / args.build_profile / 'client')], cwd=build / 'runtime',
                                  env=env, stdout=client_log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if server.poll() is not None or client.poll() is not None:
                raise RuntimeError('Runtime crashed during diagnostic')
            time.sleep(.02)
    events = re.findall(r'received data, level: (\d+), frame: (\d+), payload: (\d+)', (trial / 'server.log').read_text())
    if len(events) < 30 or any(tuple(map(int, event)) != (0, 1, args.bytes) for event in events):
        raise RuntimeError('Data was not delivered continuously and size-exactly')
    record.update(status='validated', received_events=len(events))
except Exception as error:
    record.update(status='failed', error=repr(error))
finally:
    for process in [client, server]:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
    setting.write_bytes(previous)
    fcntl.flock(lock, fcntl.LOCK_UN)
    lock.close()
    record.update(server_returncode=server.returncode if server else None,
                  client_returncode=client.returncode if client else None, ended_utc=datetime.now(timezone.utc).isoformat())
    (trial / 'run_record.json').write_text(json.dumps(record, indent=2) + '\n')
    print(trial / 'run_record.json', record['status'], flush=True)
raise SystemExit(record['status'] != 'validated')
