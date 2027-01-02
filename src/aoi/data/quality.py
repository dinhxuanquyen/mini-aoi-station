"""Tìm ảnh hỏng, mờ, tối và trùng trước khi gán nhãn hoặc train.

Cách chọn giới hạn: docs/data-quality.md. Mọi số đo tính trên ảnh xám thu nhỏ một nửa cho nhanh.
"""

import hashlib
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np

from aoi.data.dataset import read_image
from aoi.data.visa import BOARDS

GRID = 4  # chia ảnh thành 4 x 4 ô khi đo độ sáng
MIN_CONTRAST = 40  # cả ảnh ít tương phản hơn chừng này thì không có mạch nào trong đó
IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".bmp"}
THUMB = 64  # cạnh của ảnh thu nhỏ dùng để so trùng


class ImageFile(NamedTuple):
    name: str
    path: Path
    board: str | None = None  # loại mạch, None là không biết


def images_in(folder: Path) -> list[ImageFile]:
    """Mọi ảnh trong thư mục, kể cả thư mục con. Thư mục con tên pcb1 chứa ảnh của mạch pcb1."""
    paths = sorted(p for p in Path(folder).rglob("*") if p.suffix.lower() in IMAGE_TYPES and p.is_file())
    return [
        ImageFile(p.relative_to(folder).as_posix(), p, p.parent.name if p.parent.name in BOARDS else None)
        for p in paths
    ]


@dataclass(frozen=True)
class QualityLimits:
    min_sharpness: float = 0.42
    # Mỗi loại mạch chụp trên nền sáng khác nhau, nên một mức chung sẽ coi mọi ảnh pcb4 là tối.
    min_brightness: dict[str, float] = field(default_factory=lambda: {"pcb1": 105, "pcb2": 68, "pcb3": 70, "pcb4": 26})
    min_similarity: float = 0.98

    def brightness_for(self, board: str | None) -> float:
        """Không biết loại mạch thì lấy mức thấp nhất, để không báo oan."""
        return self.min_brightness.get(board, min(self.min_brightness.values()))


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

    Ảnh mờ thì mép trải ra nhiều pixel nên số này nhỏ. Lấy trung bình 0,01% điểm dốc nhất, chia cho độ tương phản
    để ảnh tối mà vẫn nét không bị coi là mờ.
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
    """Độ sáng của ô tối nhất, từ 0 đến 255. Không lấy trung bình cả ảnh, vì đèn hỏng có thể chỉ làm tối một góc."""
    cells = [cell for row in np.array_split(gray, GRID) for cell in np.array_split(row, GRID, axis=1)]
    return min(float(np.percentile(cell, 90)) for cell in cells)


def thumbprint(gray: np.ndarray) -> np.ndarray:
    """Nét riêng của ảnh. Nhân hai thumbprint với nhau ra độ giống, 1 là giống hệt.

    Ảnh cùng loại mạch trông rất giống nhau, nên bỏ phần sáng tối chung và chỉ giữ chi tiết nhỏ.
    """
    small = cv2.resize(gray, (THUMB, THUMB), interpolation=cv2.INTER_AREA).astype(np.float32)
    detail = (small - cv2.GaussianBlur(small, (0, 0), 3)).ravel()
    detail -= detail.mean()
    length = np.linalg.norm(detail)
    return detail / length if length > 0 else detail


def check_image(name: str, gray: np.ndarray, limits: QualityLimits, board: str | None = None) -> ImageQuality:
    sharpness, brightness = measure_sharpness(gray), measure_brightness(gray)
    if sharpness is None:
        return ImageQuality(name, None, round(brightness, 1), ("blank",))
    problems = []
    if sharpness < limits.min_sharpness:
        problems.append("blurry")
    if brightness < limits.brightness_for(board):
        problems.append("dark")
    return ImageQuality(name, round(sharpness, 3), round(brightness, 1), tuple(problems))


@dataclass
class _Prints:
    names: list[str]
    hashes: list[str]
    thumbs: np.ndarray


def read_half(path: Path) -> np.ndarray:
    """Ảnh xám thu nhỏ một nửa. File JPEG bị cụt là lỗi: OpenCV vẫn mở nó và tô xám phần thiếu mà không báo."""
    gray = read_image(path, cv2.IMREAD_REDUCED_GRAYSCALE_2)
    data = Path(path).read_bytes()
    if data.startswith(b"\xff\xd8") and b"\xff\xd9" not in data[-1024:]:
        raise ValueError(f"File ảnh bị cụt: {path}")
    return gray


def _read_all(images: Iterable[ImageFile], visit: Callable[[ImageFile, np.ndarray | None], None]) -> _Prints:
    """Đọc từng ảnh, đưa cho visit (None nếu hỏng) và giữ lại dấu vết để so trùng."""

    def read(image: ImageFile):
        try:
            gray = read_half(image.path)
        except (ValueError, OSError, cv2.error):  # file rỗng, cụt hoặc không phải ảnh
            return image, visit(image, None), None, None
        digest = hashlib.sha256(Path(image.path).read_bytes()).hexdigest()
        return image, visit(image, gray), digest, thumbprint(gray)

    with ThreadPoolExecutor(4) as pool:
        rows = [(image.name, digest, thumb) for image, _, digest, thumb in pool.map(read, images) if digest]
    thumbs = np.array([thumb for *_, thumb in rows], dtype=np.float32).reshape(len(rows), THUMB * THUMB)
    return _Prints([name for name, *_ in rows], [digest for _, digest, _ in rows], thumbs)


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


def check_images(images: Iterable[ImageFile], limits: QualityLimits | None = None) -> QualityReport:
    limits = limits or QualityLimits()
    images = list(images)
    found: dict[str, ImageQuality] = {}

    def measure(image: ImageFile, gray: np.ndarray | None) -> None:
        broken = ImageQuality(image.name, problems=("broken",))
        found[image.name] = broken if gray is None else check_image(image.name, gray, limits, image.board)

    prints = _read_all(images, measure)
    return QualityReport([found[i.name] for i in images], _pairs(prints, prints, limits, same_set=True))


def find_overlap(
    images: Iterable[ImageFile], held_out: Iterable[ImageFile], limits: QualityLimits | None = None
) -> list[SimilarPair]:
    """Ảnh của images trùng hoặc gần giống ảnh dùng để chấm điểm. Có ảnh như vậy trong train thì điểm cao giả."""
    limits = limits or QualityLimits()

    def skip(*_) -> None:  # chỉ so trùng, không đo nét và sáng lại lần nữa
        pass

    return _pairs(_read_all(images, skip), _read_all(held_out, skip), limits, same_set=False)
