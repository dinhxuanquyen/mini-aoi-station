"""Sự cố giả lập: làm hỏng ảnh theo trạm và theo ca, để tập tìm nguyên nhân.

Mức hỏng do ta tự đặt, không đo từ máy thật.
"""

from dataclasses import dataclass
from datetime import datetime

import cv2
import numpy as np

DAY, NIGHT = "day", "night"
IMAGE_KINDS = ("dark", "shift", "noise")
FILE_KINDS = ("missing_image", "corrupt_image", "missing_board_type")
PROCESS_KINDS = ("more_defects",)


@dataclass(frozen=True)
class Incident:
    """Một sự cố. Danh sách rỗng nghĩa là áp dụng cho tất cả."""

    id: str
    kind: str
    level: float = 1.0  # ý nghĩa tùy loại, xem apply_to_image
    stations: tuple[str, ...] = ()
    shifts: tuple[str, ...] = ()
    cells: tuple[tuple[int, int], ...] = ()  # (hàng, cột) của mạch bị ảnh hưởng
    start: datetime | None = None
    end: datetime | None = None
    chance: float = 1.0  # xác suất mỗi ảnh bị ảnh hưởng

    def __post_init__(self):
        if self.kind not in IMAGE_KINDS + FILE_KINDS + PROCESS_KINDS:
            raise ValueError(f"Loại sự cố lạ: {self.kind!r}")

    def hits_board(self, station: str, when: datetime) -> bool:
        return (
            (not self.stations or station in self.stations)
            and (not self.shifts or shift_of(when) in self.shifts)
            and (self.start is None or when >= self.start)
            and (self.end is None or when < self.end)
        )

    def hits_cell(self, row: int, col: int, rng: np.random.Generator) -> bool:
        return (not self.cells or (row, col) in self.cells) and rng.random() < self.chance


def shift_of(when: datetime) -> str:
    """Ca ngày từ 6 giờ đến trước 18 giờ, còn lại là ca đêm."""
    return DAY if 6 <= when.hour < 18 else NIGHT


def apply_to_image(image: np.ndarray, incident: Incident, rng: np.random.Generator) -> np.ndarray:
    """dark: level là phần ánh sáng mất đi ở góc tối nhất, từ 0 đến 1.
    shift: level là số pixel ảnh bị dịch. noise: level là độ lệch chuẩn của nhiễu, tính theo mức xám.
    """
    height, width = image.shape[:2]
    if incident.kind == "dark":
        # Đèn yếu dần về một góc, không tối đều cả ảnh.
        fade = np.add.outer(np.linspace(0, 1, height), np.linspace(0, 1, width)) / 2
        light = (1 - incident.level * fade).astype(np.float32)
        return (image * per_channel(light, image)).astype(np.uint8)
    if incident.kind == "shift":
        angle = rng.uniform(0, 2 * np.pi)
        matrix = np.float32([[1, 0, incident.level * np.cos(angle)], [0, 1, incident.level * np.sin(angle)]])
        return cv2.warpAffine(image, matrix, (width, height), borderMode=cv2.BORDER_REPLICATE)
    if incident.kind == "noise":
        # Nhiễu hạt to cỡ vài pixel, giống bụi hoặc ảnh chụp thiếu sáng.
        grain = cv2.GaussianBlur(rng.normal(0, 1, (height, width)).astype(np.float32), (0, 0), 1.5)
        return np.clip(image + per_channel(incident.level * grain / grain.std(), image), 0, 255).astype(np.uint8)
    return image


def per_channel(values: np.ndarray, image: np.ndarray) -> np.ndarray:
    """Ảnh màu có thêm một chiều cho 3 kênh, phải thêm chiều đó vào values thì mới nhân, cộng được."""
    return values[:, :, None] if image.ndim == 3 else values
