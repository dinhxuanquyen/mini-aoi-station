import sys
from types import SimpleNamespace

import numpy as np
import pytest

from aoi.inspection import yolo_detector
from aoi.inspection.inspector import TEMPLATE_DATASET, build_inspector, trained_with_template
from app.core.config import ROOT


@pytest.mark.parametrize(
    "path, expected",
    [
        ("/home/a/data/yolo_template/data.yaml", True),
        (r"C:\du-an\data\yolo_template\data.yaml", True),
        ("/home/a/data/yolo/data.yaml", False),
        ("data/retrain/vong1/data.yaml", False),
        (None, False),
    ],
)
def test_recognises_dataset_with_template(path, expected):
    assert trained_with_template(path) is expected


def test_folder_name_matches_the_training_scripts(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import _common

    assert _common.YOLO_TEMPLATE_ROOT.name == TEMPLATE_DATASET
    sys.modules.pop("_common")


@pytest.mark.parametrize("dataset, expected_inputs", [("yolo", 1), ("yolo_template", 2)])
def test_model_receives_the_inputs_it_was_trained_on(monkeypatch, dataset, expected_inputs):
    seen = []

    def fake_init(self, weights, device="cpu"):
        self.model = SimpleNamespace(overrides={"data": f"/x/data/{dataset}/data.yaml"})

    for detector in (yolo_detector.YoloDetector, yolo_detector.TemplateYoloDetector):
        monkeypatch.setattr(detector, "__init__", fake_init)
        monkeypatch.setattr(detector, "detect", lambda self, *images: seen.append(len(images)) or [])
    inspector = build_inspector("b2", "x.pt")
    image = np.zeros((4, 4), np.uint8)
    assert inspector.find(image, image) == []
    assert seen == [expected_inputs]
    assert inspector.needs_template is (expected_inputs == 2)
