"""Compile/test original AWStream in a local copy with local toolchain/cache only."""
from datetime import datetime, timezone
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--bins', action='store_true')
parser.add_argument('--offline', action='store_true')
parser.add_argument('--release', action='store_true')
parser.add_argument('--futures-opt-level', type=int, choices=[0])
args = parser.parse_args()
source = root / 'awstream-upstream'
build = root / 'awstream-build'
for name in ['runtime', 'profiling/evaluation']:
    destination = build / name
    if not destination.exists():
        shutil.copytree(source / name, destination)
# Never use the sample's remote server address for a local reproduction.
setting = build / 'runtime/Setting.toml'
text = setting.read_text().replace('server = "54.153.118.87"', 'server = "127.0.0.1"')
setting.write_text(text)
# Local-only binding and trace instrumentation; controller/profile logic stays byte-identical.
server = build / 'runtime/src/server.rs'
text = server.read_text().replace('let addr = ([0, 0, 0, 0], setting.port).into();',
                                 'let addr = ([127, 0, 0, 1], setting.port).into();')
marker = 'self.analytics.add(frame_num, level)?;'
if 'received data, level:' not in text:
    text = text.replace(marker, marker + '\n        info!("received data, level: {}, frame: {}, payload: {}", level, frame_num, datum.mem.len());')
text = text.replace('info!("received data, level: {}, frame: {}, payload: {}", level, frame_num, datum.mem.len());',
    'info!("received data, level: {}, frame: {}, payload: {}, wire: {}", level, frame_num, datum.mem.len(), datum.net_len());')
server.write_text(text)
source_file = build / 'runtime/src/source.rs'
text = source_file.read_text().replace('info!("add new, level: {}, size: {}", level, size);',
    'info!("add new, level: {}, frame: {}, size: {}", level, frame_num, size);')
source_file.write_text(text)
patches = []
for original in (source / 'runtime/src').glob('*.rs'):
    changed = build / 'runtime/src' / original.name
    if original.read_bytes() != changed.read_bytes():
        patches.append(''.join(difflib.unified_diff(original.read_text().splitlines(True), changed.read_text().splitlines(True),
            fromfile='upstream/runtime/src/' + original.name, tofile='build/runtime/src/' + original.name)))
(root / 'awstream_runtime_instrumentation.patch').write_text(''.join(patches))
env = os.environ.copy()
env.update(CARGO_HOME=str(root / '.cargo'), CARGO_TARGET_DIR=str(build / 'target'),
           RUSTC=str(root / '.rust/bin/rustc'), RUSTDOC=str(root / '.rust/bin/rustdoc'))
env['PATH'] = str(root / '.rust/bin') + os.pathsep + env['PATH']
command = [str(root / '.rust/bin/cargo'), 'test', '--manifest-path',
           str(build / 'runtime/Cargo.toml'), '--jobs', '2', '--lib']
if (build / 'runtime/Cargo.lock').exists():
    command.append('--locked')
if args.offline:
    command.append('--offline')
if args.release:
    command.append('--release')
if args.futures_opt_level is not None:
    command.extend(['--config', 'profile.release.package.futures.opt-level=0'])
record = {'started_utc': datetime.now(timezone.utc).isoformat(), 'status': 'running',
    'original_repository': 'https://github.com/awstream/awstream',
    'original_commit': subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip(),
    'command': command, 'rustc': subprocess.check_output([env['RUSTC'], '--version'], text=True).strip(),
    'cargo': subprocess.check_output([command[0], '--version'], text=True).strip(),
    'isolation': 'Local .rust compiler and .cargo cache; no host package or shell configuration changes',
    'runtime_started': False,
    'build_profile': 'release' if args.release else 'debug',
    'futures_opt_level_override': args.futures_opt_level,
    'instrumentation_patch_sha256': hashlib.sha256((root / 'awstream_runtime_instrumentation.patch').read_bytes()).hexdigest(),
    'source_profile_sha256': hashlib.sha256((source / 'runtime/src/profile.rs').read_bytes()).hexdigest()}
path = root / 'awstream_build.json'
if path.exists():
    previous = json.loads(path.read_text())
    archive = root / 'results' / ('awstream_build_' + previous['started_utc'].replace(':', '').replace('+', '_'))
    archive.mkdir(parents=True, exist_ok=True)
    (archive / 'run_record.json').write_bytes(path.read_bytes())
    if (root / 'awstream_build.log').exists():
        (archive / 'build.log').write_bytes((root / 'awstream_build.log').read_bytes())
    # Keep the exact failing/previous binaries available for paired diagnostics.
    for name in ['client', 'server']:
        previous_binary = build / 'target' / previous.get('build_profile', 'debug') / name
        if previous_binary.exists() and not (archive / name).exists():
            shutil.copy2(previous_binary, archive / name)
path.write_text(json.dumps(record, indent=2) + '\n')
try:
    with (root / 'awstream_build.log').open('w') as log:
        result = subprocess.run(command, cwd=build / 'runtime', env=env, stdout=log, stderr=subprocess.STDOUT)
    record['returncode'] = result.returncode
    record['status'] = 'tests_passed' if result.returncode == 0 else 'build_or_test_failed'
    if result.returncode == 0 and args.bins:
        binary_command = [str(root / '.rust/bin/cargo'), 'build', '--manifest-path',
            str(build / 'runtime/Cargo.toml'), '--jobs', '2', '--bins', '--locked']
        if args.offline:
            binary_command.append('--offline')
        if args.release:
            binary_command.append('--release')
        if args.futures_opt_level is not None:
            binary_command.extend(['--config', 'profile.release.package.futures.opt-level=0'])
        record['binary_command'] = binary_command
        with (root / 'awstream_build.log').open('a') as log:
            result = subprocess.run(binary_command, cwd=build / 'runtime', env=env, stdout=log, stderr=subprocess.STDOUT)
        record['returncode'] = result.returncode
        record['status'] = 'tests_and_binaries_passed' if result.returncode == 0 else 'binary_build_failed'
    lock = build / 'runtime/Cargo.lock'
    if lock.exists():
        (root / 'awstream_Cargo.lock').write_bytes(lock.read_bytes())
        record['cargo_lock_sha256'] = hashlib.sha256(lock.read_bytes()).hexdigest()
finally:
    record['ended_utc'] = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(record, indent=2) + '\n')
print(path, flush=True)
raise SystemExit(record.get('returncode', 1))
