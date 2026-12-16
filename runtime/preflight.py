"""Read-only runtime check. Run with the uv environment after activate.sh."""
import importlib
import json
from pathlib import Path
import platform
import sys
import traceback

root = Path(__file__).resolve().parent
report = {
    'python': platform.python_version(),
    'executable': sys.executable,
    'platform': platform.platform(),
    'model_present': (root / 'upstream/workspace/frozen_inference_graph.pb').is_file(),
    'frames': len(list((root / 'upstream/dataset/trafficcam_1/src').glob('*.png'))),
    'modules': {},
}
for name in ['numpy', 'cv2', 'yaml', 'flask', 'munch', 'networkx', 'requests', 'tensorflow']:
    try:
        module = importlib.import_module(name)
        report['modules'][name] = {'ok': True, 'version': getattr(module, '__version__', None)}
    except Exception:
        report['modules'][name] = {'ok': False, 'error': traceback.format_exc()}
print(json.dumps(report, indent=2))
sys.exit(0 if all(item['ok'] for item in report['modules'].values()) else 1)
