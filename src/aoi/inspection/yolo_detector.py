"""Module B2: tìm lỗi bằng YOLO.

Khác B1: không cần biết loại mạch, và trả thêm loại lỗi cùng độ tin cậy.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from aoi.data.dataset import Box


@dataclass(frozen=True)
class Detection:
    box: Box  # box.class_id là mã của dự án, từ 1 đến 6
    confidence: float  # từ 0 đến 1, model tự chấm; không phải xác suất đúng


def keep_confident(detections: list[Detection], threshold: float) -> list[Box]:
    """Bỏ các khung có độ tin cậy dưới ngưỡng."""
    return [d.box for d in detections if d.confidence >= threshold]


class YoloDetector:
    """Nạp model một lần rồi dùng cho nhiều ảnh, vì nạp model lâu hơn nhiều so với soi một ảnh."""

    def __init__(self, weights: Path, device: str = "cpu", min_confidence: float = 0.05):
        # Nạp ở đây để phần còn lại của dự án chạy được khi chưa cài Ultralytics.
        from ultralytics import YOLO

        if not Path(weights).is_file():
            raise FileNotFoundError(f"Không thấy file model: {weights}. Chạy scripts/train_yolo.py trước.")
        self.model = YOLO(str(weights))
        # Soi đúng cỡ ảnh lúc train. Để mặc định 640 thì model train ở 960 vẫn chạy nhưng kém đi mà không báo gì.
        size = self.model.overrides.get("imgsz", 640)
        self.options = {"device": device, "conf": min_confidence, "imgsz": size, "verbose": False}

    def detect(self, image: np.ndarray) -> list[Detection]:
        """image là ảnh màu, thứ tự kênh xanh dương, xanh lá, đỏ."""
        return to_detections(self.model.predict(image, **self.options)[0].boxes)


def to_detections(boxes) -> list[Detection]:
    """Đổi kết quả của Ultralytics sang kiểu dữ liệu của dự án."""
    rows = zip(boxes.xyxy.tolist(), boxes.cls.tolist(), boxes.conf.tolist(), strict=True)
    return [
        Detection(Box(*(round(v) for v in corners), class_id=int(class_index) + 1), confidence)
        for corners, class_index, confidence in rows
    ]
