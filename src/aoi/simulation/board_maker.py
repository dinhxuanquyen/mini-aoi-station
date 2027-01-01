"""Ghép bảng mạch giả lập từ các ảnh DeepPCB cùng nhóm.

DeepPCB không cho biết ảnh nào thuộc cùng một tấm, nên bảng ở đây KHÔNG phải bảng thật:
phần lớn ô là ảnh mẫu được làm lệch và nhiễu nhẹ (coi là tốt), xen vài ô là ảnh có lỗi thật của DeepPCB.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from aoi.data.dataset import Sample, read_gray
from aoi.simulation.good_board import make_good_board


@dataclass(frozen=True)
class BoardPlan:
    rows: int = 4
    cols: int = 6
    defect_board_rate: float = 0.15  # tỷ lệ bảng có lỗi, số tự đặt
    max_defect_tiles: int = 3  # bảng lỗi có từ 1 đến chừng này ô lỗi

    @property
    def tile_count(self) -> int:
        return self.rows * self.cols


@dataclass(frozen=True)
class Tile:
    row: int
    col: int
    image: np.ndarray
    template_path: Path
    source_name: str  # ảnh DeepPCB gốc, để truy lại và để không lẫn vào tập test
    has_defect: bool  # sự thật của phần giả lập, máy kiểm tra không được đọc


def make_board(
    samples: list[Sample], plan: BoardPlan, rng: np.random.Generator, defect_factor: float = 1.0
) -> list[Tile]:
    """Ghép một bảng. defect_factor > 1 giả lập công đoạn trước làm ra nhiều bảng lỗi hơn."""
    if not samples:
        raise ValueError("Không có ảnh nào để ghép bảng")
    defect_cells: set[int] = set()
    if rng.random() < plan.defect_board_rate * defect_factor:
        count = rng.integers(1, min(plan.max_defect_tiles, plan.tile_count) + 1)
        defect_cells = set(rng.choice(plan.tile_count, size=count, replace=False).tolist())

    picks = rng.choice(len(samples), size=plan.tile_count, replace=len(samples) < plan.tile_count)
    tiles = []
    for cell, pick in enumerate(picks):
        sample = samples[pick]
        bad = cell in defect_cells
        image = read_gray(sample.test_path) if bad else make_good_board(read_gray(sample.template_path), rng)
        tiles.append(Tile(*divmod(cell, plan.cols), image, sample.template_path, sample.name, bad))
    return tiles
