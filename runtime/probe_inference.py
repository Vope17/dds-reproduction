"""One original frame through the unchanged upstream Detector on host GPU."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
parser = argparse.ArgumentParser()
parser.add_argument('--device', choices=['gpu', 'cpu'], default='gpu')
parser.add_argument('--trace', action='store_true')
args = parser.parse_args()
if args.device == 'cpu':
    os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
import cv2
import tensorflow as tf

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'upstream'))
from backend.object_detector import Detector

model = root / 'models/faster_rcnn_resnet101_coco_2018_01_28/frozen_inference_graph.pb'
image = root / 'upstream/dataset/trafficcam_1/src/0000000000.png'
start = time.monotonic()
detector = Detector(str(model))
devices = detector.session.list_devices()
if args.device == 'gpu' and not any(d.device_type == 'GPU' for d in devices):
    detector.session.close()
    raise RuntimeError('Host GPU required; no automatic CPU fallback.')
frame = cv2.cvtColor(cv2.imread(str(image)), cv2.COLOR_BGR2RGB)
metadata = tf.compat.v1.RunMetadata()
if args.trace:
    original_run = detector.session.run
    def traced_run(*positional, **kwargs):
        kwargs['options'] = tf.compat.v1.RunOptions(trace_level=tf.compat.v1.RunOptions.FULL_TRACE)
        kwargs['run_metadata'] = metadata
        return original_run(*positional, **kwargs)
    detector.session.run = traced_run
detections, rpn = detector.infer(frame)
valid = [d for d in detections if d[0] == 'vehicle' and d[1] >= 0.3
         and d[2][2] > 0 and d[2][3] > 0]
report = {'ok': bool(valid), 'device': args.device, 'frame': str(image.relative_to(root)),
          'tensorflow': tf.__version__,
          'detections': len(detections), 'rpn_regions': len(rpn),
          'valid_vehicles': len(valid),
          'max_score': float(max((d[1] for d in detections), default=0)),
          'elapsed_seconds_including_load': time.monotonic() - start,
          'note': 'Functional smoke check; not a benchmark latency.',
          'sample_detections': [(str(label), float(score), list(map(float, box)))
                                for label, score, box in detections[:5]],
          'all_detections': [(str(label), float(score), list(map(float, box)))
                             for label, score, box in detections],
          'all_rpn': [(str(label), float(score), list(map(float, box)))
                      for label, score, box in rpn]}
if args.trace:
    report['gpu_conv_ops'] = [node.node_name for dev in metadata.step_stats.dev_stats
        if 'GPU:0' in dev.device.upper() for node in dev.node_stats
        if 'Conv2D' in node.node_name]
    if args.device == 'gpu' and not report['gpu_conv_ops']:
        report['ok'] = False
        report['trace_warning'] = 'No GPU Conv2D observed; inspect profiler naming before accepting GPU placement.'
detector.session.close()
print(json.dumps(report, indent=2))
sys.exit(0 if report['ok'] else 1)
