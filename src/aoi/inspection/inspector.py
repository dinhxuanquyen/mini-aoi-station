"""Một cửa chung để gọi B1 hoặc B2. Chọn cách nào là do phiên bản model đang dùng."""

from pathlib import Path
from typing import Protocol

import numpy as np

from aoi.inspection.finding import Finding
from aoi.inspection.template_compare import CompareConfig, find_defects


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
    """B2: YOLO. Trả về mọi khung trên 0.05 để sau này xem lại được với ngưỡng khác."""

    needs_template = False

    def __init__(self, weights: Path, device: str = "cpu"):
        from aoi.inspection.yolo_detector import YoloDetector

        self.detector = YoloDetector(weights, device=device)

    def find(self, test: np.ndarray, template: np.ndarray | None) -> list[Finding]:
        return [Finding(d.box, d.confidence) for d in self.detector.detect(test)]


def build_inspector(method: str, weights: Path | None = None) -> Inspector:
    if method == "b1":
        return TemplateInspector()
    if method == "b2" and weights is not None:
        return YoloInspector(weights)
    raise ValueError(f"Không biết cách kiểm tra: {method!r}")
