"""Materialize minimal, audited task-label changes without editing upstream files."""
import difflib
import hashlib
import json
from pathlib import Path

def replace_once(text, before, after):
    if text.count(before) != 1:
        raise RuntimeError('Unexpected upstream source for task adapter: ' + before)
    return text.replace(before, after, 1)

def adapt_metric(text, spaced):
    suffix = ', 3)' if spaced else ',3)'
    for numerator, denominator, empty in [
            ('tp', 'tp+fp', '0.0'), ('tp', 'tp+fn', '0.0'),
            ('(2.0*tp', '2.0*tp+fp+fn)', 'None')]:
        expression = 'round(' + numerator + '/(' + denominator + ')' + suffix
        condition = '(2.0*tp+fp+fn)' if empty == 'None' else '(' + denominator + ')'
        text = replace_once(text, expression, '(' + expression + ' if ' + condition + ' else ' + empty + ')')
    return text

def materialize_task(root, trial, workspace, target='persons'):
    if target not in ['vehicle', 'persons']:
        raise ValueError('Unknown published detector group')
    root, trial, workspace = map(Path, [root, trial, workspace])
    upstream = root / 'upstream'
    backend = trial / 'backend'
    if backend.is_symlink():
        backend.unlink()  # remove only the trial's link, never the author directory
    backend.mkdir(exist_ok=True)
    for name in ['__init__.py', 'object_detector.py']:
        dest = backend / name
        if not dest.exists():
            dest.symlink_to(upstream / 'backend' / name)
    changes = []
    mappings = [
        ('backend/server.py', trial / 'backend/server.py',
         lambda s: replace_once(replace_once(s, 'single_result.label == "vehicle"', 'single_result.label == "' + target + '"'),
             'self.logger.info("Server started")',
             'self.logger.info("Server started (target=' + target + '; source=%s)", __file__)')),
        ('dds_utils.py', trial / 'dds_utils.py',
         lambda s: adapt_metric(replace_once(s, 'relevant_classes = ["vehicle"]', 'relevant_classes = ["' + target + '"]'), True)),
        ('workspace/examine.py', workspace / 'examine.py',
         lambda s: adapt_metric(replace_once(s, "relevant_classes = 'vehicle'", "relevant_classes = '" + target + "'"), False)),
        # A real entry file ensures Python resolves imports to this trial, not the symlink target directory.
        ('play_video.py', trial / 'play_video.py', lambda s: s),
    ]
    for name, dest, transform in mappings:
        original = (upstream / name).read_text()
        adapted = transform(original)
        compile(adapted, str(dest), 'exec')
        if dest.is_symlink():
            dest.unlink()
        dest.write_text(adapted)
        changes.append({'source': name, 'source_sha256': hashlib.sha256(original.encode()).hexdigest(),
            'adapted_sha256': hashlib.sha256(adapted.encode()).hexdigest(),
            'patch': ''.join(difflib.unified_diff(original.splitlines(True), adapted.splitlines(True),
                fromfile='upstream/' + name, tofile='trial/' + name))})
    manifest = {'target_label': target, 'coco_ids': [1, 2, 4] if target == 'persons' else [3, 6, 7, 8],
        'scope': 'Change task label only; preserve model, ROI logic and matching. Guard undefined divisions: F1 is null when both reference and prediction have no qualifying targets.',
        'files': changes}
    (trial / 'task_adapter.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest

def materialize_person_task(root, trial, workspace):
    return materialize_task(root, trial, workspace, 'persons')
