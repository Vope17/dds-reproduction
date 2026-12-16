"""Compare meaningful vehicle detections without relying on output ordering."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
cpu = json.loads((root / 'inference_tf210_cpu.json').read_text())
gpu = json.loads((root / 'inference_tf210_gpu.json').read_text())
tolerance = 1e-4
def vehicles(report):
    return [d for d in report['all_detections'] if d[0] == 'vehicle' and
            d[1] >= 0.3 and d[2][2] > 0 and d[2][3] > 0]
a, b = vehicles(cpu), vehicles(gpu)
remaining = list(b)
differences = []
for detection in a:
    if not remaining:
        break
    closest = min(remaining, key=lambda item: max(abs(x-y) for x,y in zip(item[2], detection[2])))
    remaining.remove(closest)
    differences.append({'box_max_abs': max(abs(x-y) for x,y in zip(closest[2], detection[2])),
                        'score_abs': abs(closest[1]-detection[1])})
report = {'tolerance': tolerance,
          'cpu_valid_vehicles': len(a), 'gpu_valid_vehicles': len(b),
          'cpu_rpn_regions': cpu['rpn_regions'], 'gpu_rpn_regions': gpu['rpn_regions'],
          'max_box_abs_difference': max((d['box_max_abs'] for d in differences), default=None),
          'max_score_abs_difference': max((d['score_abs'] for d in differences), default=None),
          'gpu_conv_ops_observed': len(gpu.get('gpu_conv_ops', [])),
          'scope': 'One fixed author frame and checkpoint, not all-video equivalence.'}
report['ok'] = bool(a) and cpu['ok'] and gpu['ok'] and len(a)==len(b) and all(
    d['box_max_abs'] <= tolerance and d['score_abs'] <= tolerance for d in differences)
(root / 'tf210_cpu_gpu_comparison.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
raise SystemExit(0 if report['ok'] else 1)
