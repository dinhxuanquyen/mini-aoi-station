"""Xoay và dịch ảnh chụp cho trùng với ảnh gốc của loại bảng đó.

Ảnh VisA đặt tay nên lệch, nghiêng vài độ, có ảnh quay ngược 180 độ. Dịch vài pixel như bảng trần là không đủ.
Cách làm: tìm các điểm dễ nhận ra (SIFT) ở cả hai ảnh, ghép cặp, rồi tính phép biến đổi khớp nhiều cặp nhất.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

SCALE = 0.5  # làm việc trên ảnh thu nhỏ một nửa cho nhanh
MIN_MATCHES = 15  # ít cặp điểm khớp hơn thì coi như không căn được


class AlignmentError(Exception):
    """Không căn được ảnh: sai loại bảng, ảnh quá tối, hoặc bảng nằm ngoài khung hình."""


Area = tuple[int, int, int, int]  # x1, y1, x2, y2


@dataclass(frozen=True)
class BoardSpec:
    """Ảnh gốc của một loại bảng và hai vùng trong ảnh đó, tính bằng pixel của ảnh chụp."""

    reference: str
    body: Area  # thân bảng, dùng để so hai ảnh có chụp cùng một mạch không
    area: Area  # vùng cần soi: thân bảng, chân cắm, đèn. Khoanh thiếu chỗ nào thì lỗi ở đó chắc chắn lọt.


def shrink_area(area: Area) -> Area:
    """Đổi vùng trên ảnh chụp thành vùng trên ảnh thu nhỏ."""
    return tuple(round(v * SCALE) for v in area)


def load_board_specs(path: Path) -> dict[str, BoardSpec]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {
        board: BoardSpec(item["reference"], tuple(item["body"]), tuple(item["area"])) for board, item in data.items()
    }


@dataclass(frozen=True)
class Aligned:
    image: np.ndarray  # ảnh thu nhỏ, đã trùng với ảnh gốc
    to_reference: np.ndarray  # ma trận 3x3: điểm trên ảnh chụp (thu nhỏ) -> điểm trên ảnh gốc (thu nhỏ)


class BoardAligner:
    def __init__(self, reference: np.ndarray):
        self.sift = cv2.SIFT_create(2000)
        self.matcher = cv2.BFMatcher()
        small = shrink(reference)
        self.height, self.width = small.shape[:2]
        self.points, self.features = self._describe(small)

    def _describe(self, small: np.ndarray):
        return self.sift.detectAndCompute(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), None)

    def align(self, photo: np.ndarray) -> Aligned:
        small = shrink(photo)
        points, features = self._describe(small)
        if features is None or len(points) < MIN_MATCHES:
            raise AlignmentError("Ảnh có quá ít chi tiết để căn")
        pairs = self.matcher.knnMatch(features, self.features, k=2)
        # Chỉ giữ điểm có một bạn ghép nổi trội, bỏ điểm giống nhiều chỗ như các chân chip cạnh nhau.
        good = [p[0] for p in pairs if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
        if len(good) < MIN_MATCHES:
            raise AlignmentError(f"Chỉ khớp được {len(good)} điểm")
        source = np.float32([points[m.queryIdx].pt for m in good])
        target = np.float32([self.points[m.trainIdx].pt for m in good])
        matrix, inliers = cv2.findHomography(source, target, cv2.RANSAC, 3)
        if matrix is None or int(inliers.sum()) < MIN_MATCHES:
            raise AlignmentError("Các điểm khớp không cùng một phép xoay, dịch")
        size = (self.width, self.height)
        return Aligned(cv2.warpPerspective(small, matrix, size, borderMode=cv2.BORDER_REPLICATE), matrix)

    def place_reference(self, reference: np.ndarray, photo: np.ndarray) -> np.ndarray:
        """Xoay, dịch ngược lại: ảnh gốc trùng với ảnh chụp, để người xem so hai ảnh cùng vị trí."""
        back = np.linalg.inv(self.align(photo).to_reference)
        grow = np.diag([1 / SCALE, 1 / SCALE, 1])  # ma trận tính trên ảnh thu nhỏ, đổi về cỡ ảnh chụp
        height, width = photo.shape[:2]
        matrix = grow @ back @ np.linalg.inv(grow)
        return cv2.warpPerspective(reference, matrix, (width, height), borderMode=cv2.BORDER_REPLICATE)


def shrink(image: np.ndarray) -> np.ndarray:
    return cv2.resize(image, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
