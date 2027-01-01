from types import SimpleNamespace

import numpy as np

from aoi.data.dataset import Box
from aoi.inspection.yolo_detector import Detection, keep_confident, to_detections


def test_converts_ultralytics_result():
    boxes = SimpleNamespace(xyxy=np.array([[10.4, 20.6, 30.0, 40.0]]), cls=np.array([5.0]), conf=np.array([0.75]))
    assert to_detections(boxes) == [Detection(Box(10, 21, 30, 40, 6), 0.75)]


def test_no_detection():
    empty = SimpleNamespace(xyxy=np.empty((0, 4)), cls=np.empty(0), conf=np.empty(0))
    assert to_detections(empty) == []


def test_keep_confident_includes_threshold():
    a, b = Box(0, 0, 1, 1, 1), Box(0, 0, 2, 2, 2)
    assert keep_confident([Detection(a, 0.5), Detection(b, 0.49)], 0.5) == [a]
