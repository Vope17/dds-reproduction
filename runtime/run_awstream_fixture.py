"""Exercise native AWStream client/server on a labeled synthetic protocol fixture."""
from datetime import datetime, timezone
import csv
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
build = root / 'awstream-build'
build_record = json.loads((root / 'awstream_build.json').read_text())
if build_record['status'] != 'tests_and_binaries_passed':
    raise RuntimeError('Native client/server binaries must be built first')
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
trial = root / 'results' / ('awstream_fixture_' + stamp)
trial.mkdir(parents=True)
lock = (build / 'runtime/.fixture.lock').open('w')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
setting = build / 'runtime/Setting.toml'
previous_setting = setting.read_bytes()
with socket.socket() as temporary:
    temporary.bind(('127.0.0.1', 0))
    port = temporary.getsockname()[1]
with (trial / 'profile.csv').open('w', newline='') as stream:
    csv.writer(stream).writerows([(245.0, 320, 0, 40, .5), (730.0, 640, 0, 26, 1.0)])
with (trial / 'source.csv').open('w', newline='') as source, (trial / 'stat.csv').open('w', newline='') as stats:
    source_writer, stat_writer = csv.writer(source), csv.writer(stats)
    for width, qp, size, counts in [(320, 40, 1000, (1, 1, 1)), (640, 26, 3000, (3, 0, 0))]:
        for frame in range(1, 91):
            source_writer.writerow([width, 0, qp, frame, size])
            stat_writer.writerow([frame, width, 0, qp, *counts])
        # Original VideoSource wraps before max index: sentinel makes all 90 actual IDs reachable.
        source_writer.writerow([width, 0, qp, 91, 0])
setting.write_text('server = "127.0.0.1"\nport = %d\nprofile_path = "%s"\nsource_path = "%s"\nstat_path = "%s"\n' %
                   (port, trial / 'profile.csv', trial / 'source.csv', trial / 'stat.csv'))
record = {'started_utc': datetime.now(timezone.utc).isoformat(), 'status': 'running',
    'scope': 'Synthetic protocol fixture only; these accuracy counts are not paper/model measurements',
    'loopback_port': port, 'duration_seconds': 8, 'source_frame_ids': [1, 90],
    'source_sentinel_id': 91, 'server_command': [str(build / 'target/debug/server')],
    'client_command': [str(build / 'target/debug/client')],
    'build_record_sha256': hashlib.sha256((root / 'awstream_build.json').read_bytes()).hexdigest()}
path = trial / 'run_record.json'
path.write_text(json.dumps(record, indent=2) + '\n')
environment = os.environ.copy()
environment['RUST_LOG'] = 'info'
server = client = None
try:
    with (trial / 'server.log').open('w') as server_log, (trial / 'client.log').open('w') as client_log:
        server = subprocess.Popen(record['server_command'], cwd=build / 'runtime', env=environment,
                                  stdout=server_log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 5
        while True:
            if server.poll() is not None:
                raise RuntimeError('Native server stopped before listening')
            listeners = Path('/proc/net/tcp').read_text().splitlines()[1:]
            if any(row.split()[1] == '0100007F:%04X' % port and row.split()[3] == '0A' for row in listeners):
                break
            if time.monotonic() > deadline:
                raise RuntimeError('Native server did not open its loopback listener')
            time.sleep(.05)
        client = subprocess.Popen(record['client_command'], cwd=build / 'runtime', env=environment,
                                  stdout=client_log, stderr=subprocess.STDOUT)
        record.update(server_pid=server.pid, client_pid=client.pid)
        path.write_text(json.dumps(record, indent=2) + '\n')
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if client.poll() is not None or server.poll() is not None:
                raise RuntimeError('Native client/server stopped during fixture')
            time.sleep(.05)
    record['status'] = 'execution_finished'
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
    setting.write_bytes(previous_setting)
    fcntl.flock(lock, fcntl.LOCK_UN)
    lock.close()
    record['server_returncode'] = server.returncode if server else None
    record['client_returncode'] = client.returncode if client else None
    record['termination_expected'] = True
    if record['status'] == 'execution_finished':
        events = re.findall(r'received data, level: (\d+), frame: (\d+), payload: (\d+)', (trial / 'server.log').read_text())
        levels = sorted({int(level) for level, frame, size in events})
        record['received_events'] = len(events)
        record['levels_seen'] = levels
        valid = levels == [0, 1] and all(1 <= int(frame) <= 90 and int(size) == (1000 if int(level) == 0 else 3000)
                                      for level, frame, size in events)
        record['status'] = 'validated' if valid else 'failed'
        if not valid:
            record['error'] = 'Expected received data at both levels with matching frame IDs/payload sizes'
    record['ended_utc'] = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(record, indent=2) + '\n')
    (root / 'awstream_fixture.json').write_text(path.read_text())
    print(path, flush=True)
raise SystemExit(0 if record['status'] == 'validated' else 1)
