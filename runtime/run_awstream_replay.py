"""Measure a full clip using the original native AWStream controller and real traces."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import time

root = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def measure(events, inputs):
    """Validate receiver coverage and accumulate the selected configurations' counts."""
    if [event['segment_id'] for event in events] != list(range(1, inputs['segment_count'] + 1)):
        raise RuntimeError('Receiver did not deliver exactly one complete consecutive cycle')
    counts = [0, 0, 0]
    frames = 0
    for event in events:
        level, index = event['level'], event['segment_id'] - 1
        if not 0 <= level < len(inputs['frontier']):
            raise RuntimeError('Receiver reported an unknown configuration level')
        item = inputs['frontier'][level]
        if event['payload_bytes'] != item['segment_bytes'][index]:
            raise RuntimeError('Receiver payload differs from the actual measured encoder trace')
        if event['wire_bytes'] < event['payload_bytes']:
            raise RuntimeError('Wire data must include the entire payload')
        interval = inputs['segment_intervals'][index]
        frames += interval[1] - interval[0]
        for i, count in enumerate(item['segment_counts'][index]):
            counts[i] += count
        event.update(method=item['method'], configuration=item['configuration'],
                     original_frame_interval=interval, TP_FP_FN=item['segment_counts'][index])
    if frames != inputs['frames']:
        raise RuntimeError('Selected cycle does not cover the complete original clip')
    tp, fp, fn = counts
    denominator = 2 * tp + fp + fn
    return {'frames': frames, 'segments': len(events), 'TP': tp, 'FP': fp, 'FN': fn,
            'F1': 2 * tp / denominator if denominator else None,
            'media_bytes': sum(event['payload_bytes'] for event in events),
            'data_wire_bytes': sum(event['wire_bytes'] for event in events),
            'selected_levels': sorted({event['level'] for event in events})}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile-trial', required=True)
    args = parser.parse_args()
    if Path(args.profile_trial).name != args.profile_trial:
        parser.error('Expected a trial name, not a path')
    profile_trial = root / 'results' / args.profile_trial
    source = profile_trial / 'awstream-inputs'
    inputs = json.loads((source / 'manifest.json').read_text())
    if inputs['status'] != 'validated' or inputs['profile_trial'] != args.profile_trial:
        raise RuntimeError('Validated measured inputs are required')
    if sha(profile_trial / 'run_record.json') != inputs['profile_run_record_sha256']:
        raise RuntimeError('Profiling record changed after input generation')
    if sha(root / 'AWSTREAM_REPLAY_PROTOCOL.md') != inputs['replay_protocol_sha256']:
        raise RuntimeError('Preregistered protocol changed after input generation')
    for name, digest in inputs['csv_sha256'].items():
        if sha(source / name) != digest:
            raise RuntimeError('Native input CSV changed: ' + name)
    build = root / 'awstream-build'
    build_file = root / 'awstream_build.json'
    build_record = json.loads(build_file.read_text())
    if build_record['status'] != 'tests_and_binaries_passed' or build_record['build_profile'] != 'release':
        raise RuntimeError('Validated release client/server binaries are required')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    trial = root / 'results' / ('awstream_replay_' + args.profile_trial + '_' + stamp)
    trial.mkdir(parents=True)
    lock = (build / 'runtime/.fixture.lock').open('w')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    setting = build / 'runtime/Setting.toml'
    previous_setting = setting.read_bytes()
    for name in ['manifest.json', *inputs['csv_sha256']]:
        shutil.copy2(source / name, trial / name)
    shutil.copy2(build_file, trial / 'build_record.json')
    with socket.socket() as temporary:
        temporary.bind(('127.0.0.1', 0))
        port = temporary.getsockname()[1]
    setting.write_text('server = "127.0.0.1"\nport = %d\nprofile_path = "%s"\nsource_path = "%s"\nstat_path = "%s"\n' %
                       (port, trial / 'profile.csv', trial / 'source.csv', trial / 'stat.csv'))
    record = {'started_utc': now(), 'status': 'running', 'profile_trial': args.profile_trial,
              'scope': 'Changed-data native AWStream trace replay; offline full-clip profile, unlimited loopback, accelerated segment clock',
              'protocol_sha256': inputs['replay_protocol_sha256'], 'input_manifest_sha256': sha(source / 'manifest.json'),
              'build_record_sha256': sha(build_file), 'runner_sha256': sha(Path(__file__)),
              'model_sha256': inputs['model_sha256'], 'data_manifest_sha256': inputs['data_manifest_sha256'],
              'target_label': inputs['target_label'], 'warmup_seconds': 60,
              'native_tick_ms': inputs['native_tick_ms'], 'loopback_port': port,
              'server_command': [str(build / 'target/release/server')],
              'client_command': [str(build / 'target/release/client')],
              'binary_sha256': {name: sha(build / 'target/release' / name) for name in ['server', 'client']},
              'primary_bytes_definition': 'Encoded MP4 media payload across one full cycle; excludes warmup, probes and control messages',
              'wire_bytes_definition': 'Data message framing plus payload only; excludes probes/control; not total network traffic'}
    path = trial / 'run_record.json'

    def save():
        path.write_text(json.dumps(record, indent=2) + '\n')

    environment = os.environ.copy()
    environment['RUST_LOG'] = 'info'
    server = client = None
    pattern = re.compile(r'received data, level: (\d+), frame: (\d+), payload: (\d+), wire: (\d+)')
    events = []
    save()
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
            record.update(server_pid=server.pid, client_pid=client.pid, warmup_started_utc=now())
            save()
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                if client.poll() is not None or server.poll() is not None:
                    raise RuntimeError('Native client/server stopped during fixed warmup')
                time.sleep(.1)
            # Freeze the observation boundary after the fixed warmup. Continue from the
            # next complete receiver log line; never search for an outcome-favourable cycle.
            with (trial / 'server.log').open() as reader:
                reader.seek(0, 2)
                record.update(warmup_ended_utc=now(), measurement_log_start_byte=reader.tell())
                save()
                deadline = time.monotonic() + max(30, inputs['segment_count'] * .033 * 4)
                pending = ''
                while len(events) < inputs['segment_count']:
                    if client.poll() is not None or server.poll() is not None:
                        raise RuntimeError('Native client/server stopped before delivering the full clip')
                    pending += reader.read()
                    lines = pending.split('\n')
                    pending = lines.pop()
                    for line in lines:
                        match = pattern.search(line)
                        if not match:
                            continue
                        level, segment, payload, wire = map(int, match.groups())
                        if not events and segment != 1:
                            continue
                        if segment != len(events) + 1:
                            raise RuntimeError('Missing or duplicate receiver segment in the fixed measurement cycle')
                        events.append({'level': level, 'segment_id': segment,
                                       'payload_bytes': payload, 'wire_bytes': wire,
                                       'receiver_log_line': line})
                        if len(events) == inputs['segment_count']:
                            break
                    if time.monotonic() > deadline:
                        raise RuntimeError('Receiver did not complete one consecutive cycle before deadline')
                    time.sleep(.02)
        record.update(status='validated', measurement=measure(events, inputs), measurement_ended_utc=now())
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
        record.update(server_returncode=server.returncode if server else None,
                      client_returncode=client.returncode if client else None,
                      termination_expected=True, ended_utc=now(), receiver_events=events)
        record['log_sha256'] = {name: sha(trial / name) for name in ['server.log', 'client.log'] if (trial / name).exists()}
        save()
        print(path, record['status'], flush=True)
    return 0 if record['status'] == 'validated' else 1


if __name__ == '__main__':
    raise SystemExit(main())
