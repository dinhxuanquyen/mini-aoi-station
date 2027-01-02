"""Ghép tấm mạch giả lập từ các ảnh VisA.

Nhà máy làm nhiều mạch nhỏ trên một tấm rồi mới cắt rời. VisA chỉ có ảnh từng mạch nhỏ, nên tấm ở đây KHÔNG phải
tấm thật: các ô là ảnh chụp thật của những mạch khác nhau cùng loại, xen vài mạch có lỗi thật.
"""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from aoi.data.dataset import LabeledImage


@dataclass(frozen=True)
class BoardPlan:
    rows: int = 2
    cols: int = 4
    defect_board_rate: float = 0.15  # tỷ lệ tấm có lỗi, số tự đặt
    max_defect_tiles: int = 2  # tấm lỗi có từ 1 đến chừng này mạch lỗi

    @property
    def tile_count(self) -> int:
        return self.rows * self.cols


@dataclass(frozen=True)
class Tile:
    row: int
    col: int
    source: LabeledImage
    has_defect: bool  # sự thật của phần giả lập, máy kiểm tra không được đọc


def make_board(
    images: list[LabeledImage], plan: BoardPlan, rng: np.random.Generator, defect_factor: float = 1.0
) -> list[Tile]:
    """Ghép một tấm chỉ gồm một loại mạch. defect_factor > 1 giả lập công đoạn trước làm ra nhiều tấm lỗi hơn."""
    good, bad = defaultdict(list), defaultdict(list)
    for image in images:
        (good if image.is_good else bad)[image.board].append(image)
    boards = sorted(good.keys() & bad.keys())
    if not boards:
        raise ValueError("Cần cả ảnh tốt và ảnh lỗi của ít nhất một loại mạch")
    board = boards[rng.integers(len(boards))]

    defect_cells: set[int] = set()
    if rng.random() < plan.defect_board_rate * defect_factor:
        count = rng.integers(1, min(plan.max_defect_tiles, plan.tile_count) + 1)
        defect_cells = set(rng.choice(plan.tile_count, size=count, replace=False).tolist())

    good_picks = pick(good[board], plan.tile_count, rng)
    bad_picks = pick(bad[board], plan.tile_count, rng)
    return [
        Tile(*divmod(cell, plan.cols), (bad_picks if cell in defect_cells else good_picks)[cell], cell in defect_cells)
        for cell in range(plan.tile_count)
    ]


def pick(images: list[LabeledImage], count: int, rng: np.random.Generator) -> list[LabeledImage]:
    """Chọn ngẫu nhiên, chỉ lặp lại khi không đủ ảnh."""
    return [images[i] for i in rng.choice(len(images), size=count, replace=len(images) < count)]
