"""So B1 với một model YOLO theo cả bảng, trên cùng các bảng giả lập:

python scripts/compare_boards.py --name v2-mau

Mỗi bảng có 24 ảnh và chỉ cần một ảnh báo nhầm là cả bảng bị chặn lại, nên số đo theo ảnh chưa đủ để chọn
cách kiểm tra cho trạm. Bảng tốt và bảng có lỗi được ghép từ ảnh val, tập test không dùng tới.
"""

import argparse
import csv
from dataclasses import dataclass, field, replace
from math import sqrt

import numpy as np

from _common import DATA_ROOT, MODEL_DIR, ROOT
from aoi.data.dataset import read_gray
from aoi.data.split import board_group, load_train_val
from aoi.inspection.inspector import build_inspector
from aoi.simulation.board_maker import BoardPlan, make_board

SEED = 2024
THRESHOLDS = (0.25, 0.4, 0.5, 0.6)
ALWAYS = 1.0  # B1 không có độ tin cậy: khung nào cũng được tính ở mọi ngưỡng


@dataclass
class BoardResult:
    group: str
    has_defect: bool
    # Mỗi ô một số: độ tin cậy của khung chắc nhất, 0 nếu không có khung nào.
    good_tiles: list[float] = field(default_factory=list)
    defect_tiles: list[float] = field(default_factory=list)

    def false_alarm(self, threshold: float) -> bool:
        return any(c >= threshold for c in self.good_tiles)

    def caught(self, threshold: float) -> bool:
        """Chỉ tính khi khung nằm ở ô có lỗi. Báo nhầm ở ô khác không phải là bắt được lỗi."""
        return any(c >= threshold for c in self.defect_tiles)


def interval(hits: int, total: int) -> str:
    """Khoảng 95% do may rủi (công thức Wilson). Ít bảng thì khoảng này rất rộng."""
    if total == 0:
        return "không có"
    z2 = 1.96**2
    center = (hits + z2 / 2) / (total + z2)
    half = 1.96 * sqrt(hits * (total - hits) / total + z2 / 4) / (total + z2)
    return f"{max(0.0, center - half):.1%} đến {min(1.0, center + half):.1%}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="tên model trong models/")
    parser.add_argument("--good", type=int, default=240, help="số bảng tốt")
    parser.add_argument("--defect", type=int, default=60, help="số bảng có lỗi")
    args = parser.parse_args()

    _, val = load_train_val(DATA_ROOT)
    pools: dict[str, list] = {}
    for sample in val:
        pools.setdefault(board_group(sample), []).append(sample)
    groups = sorted(pools)
    methods = {"B1": build_inspector("b1"), args.name: build_inspector("b2", MODEL_DIR / f"{args.name}.pt")}
    results: dict[str, list[BoardResult]] = {m: [] for m in methods}
    alarms = []

    for index in range(args.good + args.defect):
        group, has_defect = groups[index % len(groups)], index >= args.good
        plan = replace(BoardPlan(), defect_board_rate=float(has_defect))
        tiles = make_board(pools[group], plan, np.random.default_rng([SEED, index]))
        for method, inspector in methods.items():
            board = BoardResult(group, has_defect)
            for tile in tiles:
                found = inspector.find(tile.image, read_gray(tile.template_path))
                scores = [ALWAYS if f.confidence is None else f.confidence for f in found]
                (board.defect_tiles if tile.has_defect else board.good_tiles).append(max(scores, default=0.0))
                if not tile.has_defect:
                    for f, score in zip(found, scores, strict=True):
                        if score >= THRESHOLDS[0]:
                            b = f.box
                            alarms.append(
                                [method, index, tile.row, tile.col, tile.source_name, round(score, 2), b.class_id]
                                + [b.x1, b.y1, b.x2, b.y2]
                            )
            results[method].append(board)
        if (index + 1) % 30 == 0:
            print(f"  {index + 1}/{args.good + args.defect} bảng", flush=True)

    lines = [
        "| Cách kiểm tra | Ngưỡng | Bảng tốt bị báo | Khoảng 95% | Ảnh tốt bị báo | Bảng lỗi bắt được | Ảnh lỗi |"
        "|---|---|---|---|---|---|---|",
    ]
    for method, boards in results.items():
        good, bad = [b for b in boards if not b.has_defect], [b for b in boards if b.has_defect]
        for threshold in THRESHOLDS[:1] if method == "B1" else THRESHOLDS:
            hits = sum(b.false_alarm(threshold) for b in good)
            tiles = [c for b in good for c in b.good_tiles]
            defects = [c for b in bad for c in b.defect_tiles]
            lines.append(
                f"| {method} | {'không có' if method == 'B1' else threshold} | {hits} / {len(good)} "
                f"| {interval(hits, len(good))} | {sum(c >= threshold for c in tiles)} / {len(tiles)} "
                f"| {sum(b.caught(threshold) for b in bad)} / {len(bad)} "
                f"| {sum(c >= threshold for c in defects)} / {len(defects)} |"
            )
    text = "\n".join(lines) + "\n"
    output = ROOT / "reports" / "step5"
    output.mkdir(parents=True, exist_ok=True)
    (output / f"so_theo_bang_{args.name}.md").write_text(text, encoding="utf-8")
    with open(output / f"bao_nham_{args.name}.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow("cach,bang,hang,cot,anh_goc,do_tin_cay,loai,x1,y1,x2,y2".split(","))
        writer.writerows(alarms)
    print(text)


if __name__ == "__main__":
    main()
