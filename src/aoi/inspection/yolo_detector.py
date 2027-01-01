"""Module B2: tìm lỗi bằng YOLO.

Khác B1: không cần ảnh mẫu, và trả thêm loại lỗi cùng độ tin cậy.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from aoi.data.dataset import Box
from aoi.inspection.fusion import fuse
from aoi.inspection.inspector import trained_with_template


@dataclass(frozen=True)
class Detection:
    box: Box  # box.class_id dùng mã DeepPCB, từ 1 đến 6
    confidence: float  # từ 0 đến 1, model tự chấm; không phải xác suất đúng


def keep_confident(detections: list[Detection], threshold: float) -> list[Box]:
    """Bỏ các khung có độ tin cậy dưới ngưỡng."""
    return [d.box for d in detections if d.confidence >= threshold]


class YoloDetector:
    """Nạp model một lần rồi dùng cho nhiều ảnh, vì nạp model lâu hơn nhiều so với soi một ảnh."""

    def __init__(self, weights: Path, device: str = "cpu", min_confidence: float = 0.05, image_size: int = 640):
        # Nạp ở đây để phần còn lại của dự án chạy được khi chưa cài Ultralytics.
        from ultralytics import YOLO

        if not Path(weights).is_file():
            raise FileNotFoundError(f"Không thấy file model: {weights}. Chạy scripts/train_yolo.py trước.")
        self.model = YOLO(str(weights))
        self.options = {"device": device, "conf": min_confidence, "imgsz": image_size, "verbose": False}

    def detect(self, gray: np.ndarray) -> list[Detection]:
        return self.predict(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))  # YOLO nhận ảnh 3 kênh màu

    def predict(self, image: np.ndarray) -> list[Detection]:
        return to_detections(self.model.predict(image, **self.options)[0].boxes)


class TemplateYoloDetector(YoloDetector):
    """Bản thử ở Bước 3: YOLO được xem cả ảnh mẫu. Chỉ dùng với model train bằng prepare_yolo.py --with-template."""

    def detect(self, gray: np.ndarray, template: np.ndarray) -> list[Detection]:
        return self.predict(fuse(gray, template))


def open_detector(weights: Path, device: str, min_confidence: float) -> Callable[..., list[Detection]]:
    """Trả về hàm soi(ảnh, mẫu). Model train thường thì bỏ qua mẫu, model train kèm ảnh mẫu thì dùng."""
    detector = YoloDetector(weights, device, min_confidence)
    if trained_with_template(detector.model.overrides.get("data")):
        return TemplateYoloDetector(weights, device, min_confidence).detect
    return lambda test, _template: detector.detect(test)


def to_detections(boxes) -> list[Detection]:
    """Đổi kết quả của Ultralytics sang kiểu dữ liệu của dự án."""
    rows = zip(boxes.xyxy.tolist(), boxes.cls.tolist(), boxes.conf.tolist(), strict=True)
    return [
        Detection(Box(*(round(v) for v in corners), class_id=int(class_index) + 1), confidence)
        for corners, class_index, confidence in rows
    ]
