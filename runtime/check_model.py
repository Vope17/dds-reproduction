"""Validate the published model against DDS tensor names before running trials."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import tensorflow as tf

root = Path(__file__).resolve().parent
model = root / 'models/faster_rcnn_resnet101_coco_2018_01_28/frozen_inference_graph.pb'
source = root / 'upstream/backend/object_detector.py'
required = ['image_tensor:0', 'num_detections:0', 'detection_boxes:0',
            'detection_scores:0', 'detection_classes:0']
for node in ast.walk(ast.parse(source.read_text())):
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and
                                          t.id == 'key_tensor_map' for t in node.targets):
        required.extend(ast.literal_eval(node.value).values())
graph_def = tf.compat.v1.GraphDef()
graph_def.ParseFromString(model.read_bytes())
graph = tf.Graph()
with graph.as_default():
    tf.import_graph_def(graph_def, name='')
names = {tensor.name for op in graph.get_operations() for tensor in op.outputs}
report = {'model': str(model.relative_to(root)),
          'sha256': hashlib.sha256(model.read_bytes()).hexdigest(),
          'tensorflow': tf.__version__,
          'required_tensors': {name: name in names for name in required}}
report['ok'] = all(report['required_tensors'].values())
if not report['ok']:
    report['related_tensors'] = sorted(name for name in names if
        ('Gather/Gather' in name or 'ResizeToRange/stack' in name))
print(json.dumps(report, indent=2))
sys.exit(0 if report['ok'] else 1)
