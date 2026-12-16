"""Require actual GPU placement; never silently substitute CPU execution."""
import json
import sys
import traceback
import numpy as np
import tensorflow as tf
from tensorflow.python.client import device_lib

report = {'tensorflow': tf.__version__}
try:
    report['devices'] = [{'name': d.name, 'type': d.device_type}
                         for d in device_lib.list_local_devices()]
    if not any(d['type'] == 'GPU' for d in report['devices']):
        report['ok'] = False
        report['reason'] = 'No GPU registered in this TensorFlow runtime; inspect stderr.'
    else:
        graph = tf.Graph()
        with graph.as_default(), tf.device('/GPU:0'):
            left = tf.placeholder(tf.float32, [2, 2])
            right = tf.placeholder(tf.float32, [2, 2])
            product = tf.matmul(left, right)
            image = tf.placeholder(tf.float32, [1, 16, 16, 3])
            kernel = tf.placeholder(tf.float32, [3, 3, 3, 4])
            convolution = tf.nn.conv2d(image, kernel, [1, 1, 1, 1], 'SAME')
        config = tf.ConfigProto(allow_soft_placement=False)
        config.gpu_options.allow_growth = True
        with tf.Session(graph=graph, config=config) as session:
            report['product'] = session.run(product, {
                left: [[1, 2], [3, 4]], right: [[1, 0], [0, 1]]}).tolist()
            conv = session.run(convolution, {
                image: np.ones([1, 16, 16, 3], dtype=np.float32),
                kernel: np.ones([3, 3, 3, 4], dtype=np.float32)})
            report['conv_center'] = float(conv[0, 8, 8, 0])
            report['conv_shape'] = list(conv.shape)
        report['ok'] = (report['product'] == [[1, 2], [3, 4]] and
                        report['conv_center'] == 27.0)
except Exception:
    report['ok'] = False
    report['error'] = traceback.format_exc()
print(json.dumps(report, indent=2))
sys.exit(0 if report['ok'] else 1)
