"""Tìm ảnh hỏng, mờ, tối và trùng trước khi gán nhãn hoặc train.

Các số đo không phụ thuộc bảng mạch dày hay thưa đường đồng, nên dùng chung một giới hạn cho mọi loại bảng.
Cách chọn giới hạn: docs/data-quality.md.
"""

import hashlib
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from aoi.data.dataset import read_gray

GRID = 4  # chia ảnh thành 4 x 4 ô khi đo độ sáng
MIN_CONTRAST = 40  # ô ít tương phản hơn chừng này thì không có cả nền lẫn đồng
IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".bmp"}
THUMB = 32  # cạnh của ảnh thu nhỏ dùng để so trùng


def images_in(folder: Path) -> list[tuple[str, Path]]:
    """Mọi ảnh trong thư mục, kể cả thư mục con. Tên là đường dẫn tính từ folder."""
    paths = sorted(p for p in Path(folder).rglob("*") if p.suffix.lower() in IMAGE_TYPES and p.is_file())
    return [(p.relative_to(folder).as_posix(), p) for p in paths]


@dataclass(frozen=True)
class QualityLimits:
    min_sharpness: float = 0.45
    min_brightness: float = 205
    min_similarity: float = 0.97


@dataclass(frozen=True)
class ImageQuality:
    name: str
    sharpness: float | None = None  # None: không đo được
    brightness: float | None = None
    problems: tuple[str, ...] = ()  # broken, blank, blurry, dark


@dataclass(frozen=True)
class SimilarPair:
    """second giống first. exact: cùng một file. Không exact: chỉ nhìn gần giống, phải mở ra xem."""

    first: str
    second: str
    exact: bool
    similarity: float


@dataclass
class QualityReport:
    images: list[ImageQuality] = field(default_factory=list)
    pairs: list[SimilarPair] = field(default_factory=list)

    @property
    def flagged(self) -> list[ImageQuality]:
        return [i for i in self.images if i.problems]


def measure_sharpness(gray: np.ndarray) -> float | None:
    """Mép rõ nhất đổi màu nhanh tới đâu: 1 là đổi trọn từ đen sang trắng chỉ trong một pixel.

    Ảnh mờ thì mép trải ra nhiều pixel nên số này nhỏ. Lấy trung bình 0,01% điểm dốc nhất,
    vì lấy rộng hơn thì ảnh chỉ có một đốm đồng nhỏ cũng bị coi là mờ.
    """
    contrast = float(gray.max()) - float(gray.min())
    if contrast < MIN_CONTRAST or min(gray.shape) < 2:
        return None
    image = gray.astype(np.float32) / contrast
    across, down = np.abs(np.diff(image, axis=1))[:-1], np.abs(np.diff(image, axis=0))[:, :-1]
    steps = np.maximum(across, down).ravel()
    count = max(1, steps.size // 10_000)
    return float(np.partition(steps, -count)[-count:].mean())


def measure_brightness(gray: np.ndarray) -> float:
    """Độ sáng của nền ở ô tối nhất, từ 0 đến 255.

    Không lấy trung bình cả ảnh, vì bảng nhiều đồng vốn đã đen, và vì đèn hỏng có thể chỉ làm tối một góc.
    Ô toàn đồng không có nền để đo nên bỏ qua.
    """
    levels = []
    for row in np.array_split(gray, GRID):
        for cell in np.array_split(row, GRID, axis=1):
            low, high = float(cell.min()), float(cell.max())
            if high - low >= MIN_CONTRAST:
                levels.append(float(np.median(cell[cell > (low + high) / 2])))
    return min(levels) if levels else float(np.median(gray))


def thumbprint(gray: np.ndarray) -> np.ndarray:
    """Ảnh thu nhỏ, bỏ độ sáng và độ tương phản. Nhân hai thumbprint với nhau ra độ giống, 1 là giống hệt."""
    small = cv2.resize(gray, (THUMB, THUMB), interpolation=cv2.INTER_AREA).astype(np.float64).ravel()
    small -= small.mean()
    length = np.linalg.norm(small)
    return small / length if length > 0 else small


def check_image(name: str, gray: np.ndarray, limits: QualityLimits) -> ImageQuality:
    sharpness, brightness = measure_sharpness(gray), measure_brightness(gray)
    if sharpness is None:
        return ImageQuality(name, None, round(brightness, 1), ("blank",))
    problems = []
    if sharpness < limits.min_sharpness:
        problems.append("blurry")
    if brightness < limits.min_brightness:
        problems.append("dark")
    return ImageQuality(name, round(sharpness, 3), round(brightness, 1), tuple(problems))


@dataclass
class _Prints:
    names: list[str]
    hashes: list[str]
    thumbs: np.ndarray


def read_whole(path: Path) -> np.ndarray:
    """Như read_gray, nhưng không nhận file JPEG bị cụt. OpenCV vẫn mở file cụt và tô xám phần thiếu mà không báo."""
    gray = read_gray(path)
    data = Path(path).read_bytes()
    if data.startswith(b"\xff\xd8") and b"\xff\xd9" not in data[-1024:]:
        raise ValueError(f"File ảnh bị cụt: {path}")
    return gray


def _read_all(images: Iterable[tuple[str, Path]], visit: Callable[[str, np.ndarray | None], None]) -> _Prints:
    """Đọc từng ảnh, đưa cho visit (None nếu hỏng) và giữ lại dấu vết để so trùng."""
    names, hashes, thumbs = [], [], []
    for name, path in images:
        try:
            gray = read_whole(path)
        except (ValueError, OSError, cv2.error):  # file rỗng, cụt hoặc không phải ảnh
            visit(name, None)
            continue
        visit(name, gray)
        names.append(name)
        hashes.append(hashlib.sha256(Path(path).read_bytes()).hexdigest())
        thumbs.append(thumbprint(gray))
    return _Prints(names, hashes, np.array(thumbs).reshape(len(thumbs), THUMB * THUMB))


def _pairs(a: _Prints, b: _Prints, limits: QualityLimits, same_set: bool) -> list[SimilarPair]:
    similarity = a.thumbs @ b.thumbs.T
    exact = np.array(a.hashes, dtype=object)[:, None] == np.array(b.hashes, dtype=object)[None, :]
    hit = (similarity >= limits.min_similarity) | exact
    if same_set:
        hit = np.triu(hit, k=1)  # không so ảnh với chính nó, mỗi cặp chỉ kể một lần
    found = [
        SimilarPair(
            a.names[i], b.names[j], bool(exact[i, j]), 1.0 if exact[i, j] else round(float(similarity[i, j]), 3)
        )
        for i, j in zip(*np.nonzero(hit), strict=True)
    ]
    return sorted(found, key=lambda p: (not p.exact, -p.similarity, p.first, p.second))


def check_images(images: Iterable[tuple[str, Path]], limits: QualityLimits | None = None) -> QualityReport:
    """images là các cặp (tên, đường dẫn)."""
    limits = limits or QualityLimits()
    rows = []

    def measure(name: str, gray: np.ndarray | None) -> None:
        rows.append(ImageQuality(name, problems=("broken",)) if gray is None else check_image(name, gray, limits))

    prints = _read_all(images, measure)
    return QualityReport(rows, _pairs(prints, prints, limits, same_set=True))


def find_overlap(
    images: Iterable[tuple[str, Path]], held_out: Iterable[tuple[str, Path]], limits: QualityLimits | None = None
) -> list[SimilarPair]:
    """Ảnh của images trùng hoặc gần giống ảnh dùng để chấm điểm. Có ảnh như vậy trong train thì điểm cao giả."""
    limits = limits or QualityLimits()

    def skip(*_) -> None:  # chỉ so trùng, không đo nét và sáng lại lần nữa
        pass

    return _pairs(_read_all(images, skip), _read_all(held_out, skip), limits, same_set=False)
