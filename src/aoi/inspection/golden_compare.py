"""B1 cho bảng đã gắn linh kiện: so ảnh với nhiều bảng tốt cùng loại.

Một ảnh mẫu là không đủ, vì bảng tốt vẫn khác nhau: chip in chữ khác, thiếc bóng khác, đèn cắm hơi lệch.
Nên với mỗi điểm ảnh, ta ghi lại màu thấp nhất và cao nhất từng thấy ở các bảng tốt. Khi kiểm tra, điểm nào có màu
nằm ngoài khoảng đó càng xa thì càng đáng nghi.

B1 chỉ trả lời "khác bảng tốt ở đâu", không trả lời "đó là loại lỗi gì".
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from aoi.data.dataset import Box
from aoi.inspection.alignment import SCALE, Aligned, Area, BoardAligner
from aoi.inspection.finding import Finding


@dataclass(frozen=True)
class GoldenConfig:
    """Giá trị mặc định được chọn bằng scripts/tune_golden.py trên ảnh train. Đơn vị là pixel của ảnh gốc."""

    tolerance: int = 0  # căn ảnh còn lệch chừng này pixel thì bỏ qua; học từ nhiều bảng tốt thì không cần
    merge_size: int = 22  # các mảnh cách nhau dưới khoảng này được nối thành một khung
    padding: int = 14  # nới khung mỗi phía, vì vùng lỗi gốc được tô rộng hơn chỗ khác màu


def odd(size: float) -> int:
    """Kích thước ô vuông cho phép nở và co ảnh, phải là số lẻ."""
    return 2 * round(size / 2) + 1


def square(size: int) -> np.ndarray:
    return np.ones((size, size), np.uint8)


def to_features(image: np.ndarray) -> np.ndarray:
    """Đổi sang hệ màu Lab (độ sáng, xanh lá-đỏ, xanh dương-vàng) rồi làm mờ nhẹ cho bớt nhiễu."""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float32)
    return cv2.GaussianBlur(lab, (0, 0), 1.5)


@dataclass(frozen=True)
class GoldenModel:
    """Khoảng màu của các bảng tốt thuộc một loại bảng, trong vùng cần soi."""

    low: np.ndarray
    high: np.ndarray
    area: Area
    limit: float  # điểm đáng nghi từ mức này trở lên thì báo

    def save(self, path: Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, low=self.low, high=self.high, area=self.area, limit=self.limit)

    @classmethod
    def load(cls, path: Path) -> "GoldenModel":
        with np.load(path) as data:
            return cls(data["low"], data["high"], tuple(int(v) for v in data["area"]), float(data["limit"]))


def crop(image: np.ndarray, area: Area) -> np.ndarray:
    x1, y1, x2, y2 = area
    return image[y1:y2, x1:x2]


def learn_range(good_images: Iterable[np.ndarray], area: Area) -> tuple[np.ndarray, np.ndarray]:
    """Màu thấp nhất và cao nhất tại từng điểm. good_images là ảnh ĐÃ căn."""
    low = high = None
    for image in good_images:
        features = to_features(crop(image, area))
        low = features if low is None else np.minimum(low, features)
        high = features if high is None else np.maximum(high, features)
    if low is None:
        raise ValueError("Cần ít nhất một ảnh tốt")
    return low, high


def suspicion(image: np.ndarray, model: GoldenModel, cfg: GoldenConfig) -> np.ndarray:
    """Mỗi điểm lệch ra ngoài khoảng màu của bảng tốt bao nhiêu. image là ảnh ĐÃ căn."""
    features = to_features(crop(image, model.area))
    near = square(odd(cfg.tolerance * SCALE))
    # Nới khoảng màu theo các điểm bên cạnh, để ảnh căn lệch một chút không bị báo ở mọi mép linh kiện.
    low, high = cv2.erode(model.low, near), cv2.dilate(model.high, near)
    outside = np.maximum(np.maximum(low - features, features - high), 0)
    return cv2.blur(np.sqrt((outside**2).sum(axis=2)), (7, 7))


def choose_limit(good_scores: list[float], false_alarm: float) -> float:
    """Mức báo lỗi sao cho chừng false_alarm phần ảnh tốt (ảnh KHÔNG dùng để học khoảng màu) bị báo."""
    if not good_scores:
        raise ValueError("Cần ảnh tốt để chọn mức báo lỗi")
    return float(np.quantile(good_scores, 1 - false_alarm))


def excess(peak: float, limit: float) -> float:
    """Đổi điểm đáng nghi thành số từ 0 đến 1: 0 là vừa chạm mức báo lỗi, 0,5 là gấp đôi mức, 0,75 là gấp bốn."""
    return 1 - limit / peak if peak > limit else 0.0


def regions_from(score: np.ndarray, model: GoldenModel, aligned: Aligned, cfg: GoldenConfig, size) -> list[Finding]:
    """Khoanh vùng vượt mức, rồi đổi khung về tọa độ của ảnh chụp gốc. size là (rộng, cao) của ảnh chụp."""
    hot = (score > model.limit).astype(np.uint8)
    joined = cv2.morphologyEx(hot, cv2.MORPH_CLOSE, square(odd(cfg.merge_size * SCALE)))
    count, parts = cv2.connectedComponents(joined, connectivity=8)
    back = np.linalg.inv(aligned.to_reference)
    width, height = size
    found = []
    for index in range(1, count):
        ys, xs = np.nonzero((parts == index) & (hot > 0))
        peak = float(score[ys, xs].max())
        x1, y1 = xs.min() + model.area[0], ys.min() + model.area[1]
        x2, y2 = xs.max() + 1 + model.area[0], ys.max() + 1 + model.area[1]
        corners = np.float32([[[x1, y1], [x2, y1], [x2, y2], [x1, y2]]])
        placed = cv2.perspectiveTransform(corners, back)[0] / SCALE
        left, top = np.floor(placed.min(axis=0)).astype(int) - cfg.padding
        right, bottom = np.ceil(placed.max(axis=0)).astype(int) + cfg.padding
        box = Box(max(0, int(left)), max(0, int(top)), min(width, int(right)), min(height, int(bottom)))
        if box.x1 < box.x2 and box.y1 < box.y2:  # vùng nằm ngoài ảnh chụp thì bỏ
            found.append(Finding(box, round(excess(peak, model.limit), 4)))
    return found


class GoldenInspector:
    """Soi một loại bảng. Ném AlignmentError khi không căn được: nơi gọi phải coi là CẦN KIỂM TRA, không được ĐẠT."""

    def __init__(self, reference: np.ndarray, model: GoldenModel, cfg: GoldenConfig | None = None):
        self.aligner = BoardAligner(reference)
        self.model = model
        self.cfg = cfg or GoldenConfig()

    def find(self, photo: np.ndarray) -> list[Finding]:
        aligned = self.aligner.align(photo)
        score = suspicion(aligned.image, self.model, self.cfg)
        height, width = photo.shape[:2]
        return regions_from(score, self.model, aligned, self.cfg, (width, height))
