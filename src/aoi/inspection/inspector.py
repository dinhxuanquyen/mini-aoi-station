"""Một cửa chung để gọi B1 hoặc B2. Chọn cách nào là do phiên bản model đang dùng."""

import re
from pathlib import Path
from typing import Protocol

import numpy as np

from aoi.inspection.finding import Finding
from aoi.inspection.template_compare import CompareConfig, find_defects

TEMPLATE_DATASET = "yolo_template"


class Inspector(Protocol):
    needs_template: bool

    def find(self, test: np.ndarray, template: np.ndarray | None) -> list[Finding]: ...


class TemplateInspector:
    """B1: so với ảnh mẫu. Không biết loại lỗi, không có độ tin cậy."""

    needs_template = True

    def __init__(self, config: CompareConfig | None = None):
        self.config = config or CompareConfig()

    def find(self, test: np.ndarray, template: np.ndarray | None) -> list[Finding]:
        if template is None:
            raise ValueError("B1 cần ảnh mẫu")
        return [Finding(box) for box in find_defects(test, template, self.config)]


class YoloInspector:
    """B2: YOLO. Trả về mọi khung trên 0.05 để sau này xem lại được với ngưỡng khác.

    Có model được train kèm ảnh mẫu. Gọi nó như YOLO thường thì vẫn ra khung nhưng sai mà không báo lỗi,
    nên cách gọi được chọn theo bộ dữ liệu ghi trong file trọng số, không dựa vào tên file.
    """

    def __init__(self, weights: Path, device: str = "cpu"):
        from aoi.inspection.yolo_detector import TemplateYoloDetector, YoloDetector

        self.detector = YoloDetector(weights, device=device)
        self.needs_template = trained_with_template(self.detector.model.overrides.get("data"))
        if self.needs_template:
            self.detector = TemplateYoloDetector(weights, device=device)

    def find(self, test: np.ndarray, template: np.ndarray | None) -> list[Finding]:
        found = self.detector.detect(test, template) if self.needs_template else self.detector.detect(test)
        return [Finding(d.box, d.confidence) for d in found]


def trained_with_template(data_yaml: str | None) -> bool:
    """Bộ dữ liệu kèm ảnh mẫu nằm trong thư mục riêng, do prepare_yolo.py --with-template tạo ra."""
    return TEMPLATE_DATASET in re.split(r"[\\/]", str(data_yaml or ""))


def build_inspector(method: str, weights: Path | None = None) -> Inspector:
    if method == "b1":
        return TemplateInspector()
    if method == "b2" and weights is not None:
        return YoloInspector(weights)
    raise ValueError(f"Không biết cách kiểm tra: {method!r}")
