"""Một cửa chung để gọi B1 hoặc B2. Chọn cách nào là do phiên bản model đang dùng."""

from pathlib import Path
from typing import Protocol

import numpy as np

from aoi.data.dataset import read_image
from aoi.inspection.alignment import load_board_specs
from aoi.inspection.finding import Finding
from aoi.inspection.golden_compare import GoldenInspector, GoldenModel


class Inspector(Protocol):
    needs_board: bool  # True: phải biết loại mạch mới soi được

    def find(self, image: np.ndarray, board: str | None) -> list[Finding]: ...


class GoldenSetInspector:
    """B1: so với các bảng tốt cùng loại. Không biết loại lỗi. Độ tin cậy là mức màu vượt khỏi khoảng của bảng tốt.

    Ném AlignmentError khi không căn được ảnh. Nơi gọi phải coi là CẦN KIỂM TRA.
    """

    needs_board = True

    def __init__(self, golden_dir: Path, boards_file: Path, data_root: Path):
        self.boards = {}
        for board, spec in load_board_specs(boards_file).items():
            model = GoldenModel.load(Path(golden_dir) / f"{board}.npz")
            self.boards[board] = GoldenInspector(read_image(Path(data_root) / spec.reference), model)

    def find(self, image: np.ndarray, board: str | None) -> list[Finding]:
        if board is None:
            raise ValueError("B1 cần biết loại mạch")
        return self.boards[board].find(image)


class YoloInspector:
    """B2: YOLO. Trả về mọi khung trên 0.05 để sau này xem lại được với ngưỡng khác."""

    needs_board = False

    def __init__(self, weights: Path, device: str = "cpu"):
        from aoi.inspection.yolo_detector import YoloDetector  # nạp muộn vì Ultralytics nặng

        self.detector = YoloDetector(weights, device)

    def find(self, image: np.ndarray, board: str | None) -> list[Finding]:
        return [Finding(d.box, round(d.confidence, 4)) for d in self.detector.detect(image)]
