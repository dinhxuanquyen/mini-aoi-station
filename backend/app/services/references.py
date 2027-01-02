"""Ảnh mạch tốt để QC và người gán nhãn đặt cạnh ảnh đang xem."""

import threading
from pathlib import Path

import cv2
import numpy as np

from aoi.data.dataset import read_image
from aoi.inspection.alignment import AlignmentError, BoardAligner, load_board_specs


class ReferencePhotos:
    def __init__(self, boards_file: Path, data_root: Path):
        self.specs = load_board_specs(boards_file)
        self.data_root = Path(data_root)
        self._loaded: dict[str, tuple[np.ndarray, BoardAligner]] = {}
        self._lock = threading.Lock()

    def _load(self, board: str) -> tuple[np.ndarray, BoardAligner]:
        with self._lock:
            if board not in self._loaded:
                reference = read_image(self.data_root / self.specs[board].reference)
                self._loaded[board] = reference, BoardAligner(reference)
            return self._loaded[board]

    def beside(self, board: str, photo: np.ndarray) -> bytes:
        """Ảnh mạch tốt, đã xoay và dịch cho trùng với photo, để cùng một chỗ nằm cùng một vị trí ở hai ảnh.

        Không căn được thì trả ảnh gốc: xem lệch vẫn hơn không có gì.
        """
        reference, aligner = self._load(board)
        try:
            image = aligner.place_reference(reference, photo)
        except AlignmentError:
            image = reference
        return cv2.imencode(".jpg", image)[1].tobytes()
