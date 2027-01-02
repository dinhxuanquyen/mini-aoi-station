"""Chia ảnh VisA thành train, val, test.

- test giữ đúng như tác giả chia, chỉ dùng để chấm lần cuối.
- val lấy 1/4 phần train của tác giả, chọn ngẫu nhiên theo từng loại bảng, ảnh tốt và ảnh lỗi riêng.
- Ảnh rất giống nhau có thể chụp cùng một mạch. Chúng phải nằm chung một tập; ảnh giống ảnh test thì bỏ hẳn.
- 1/3 của val đóng vai hàng sản xuất (line), phần còn lại (compare) để so model cũ với model mới.
  Ảnh line mà máy làm sai sẽ được đưa vào train lại, nên hai phần không được chung mạch nào.
"""

from __future__ import annotations

import csv
import random
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from aoi.data.visa import Photo

VAL_SHARE = 0.25
LINE_SHARE = 1 / 3
SEED = 2024
DROPPED = "dropped"


def group_similar(names: Iterable[str], pairs: Iterable[tuple[str, str]]) -> list[list[str]]:
    """Gom thành nhóm: A giống B, B giống C thì A, B, C chung nhóm."""
    parent = {name: name for name in names}

    def root(name: str) -> str:
        while parent[name] != name:
            parent[name] = parent[parent[name]]
            name = parent[name]
        return name

    for a, b in pairs:
        parent[root(a)] = root(b)
    groups = defaultdict(list)
    for name in parent:
        groups[root(name)].append(name)
    return sorted(sorted(g) for g in groups.values())


def make_split(photos: list[Photo], pairs: Iterable[tuple[str, str]], seed: int = SEED) -> dict[str, str]:
    """Trả về {tên ảnh: train, val, test hoặc dropped}."""
    by_name = {p.name: p for p in photos}
    result = {}
    waiting = defaultdict(list)  # nhóm chưa chia, theo loại bảng và có ảnh lỗi hay không
    for group in group_similar(by_name, pairs):
        members = [by_name[name] for name in group]
        if any(p.official_split == "test" for p in members):
            for p in members:
                result[p.name] = "test" if p.official_split == "test" else DROPPED
        else:
            waiting[members[0].board, all(p.is_good for p in members)].append(group)

    result.update(divide(waiting, VAL_SHARE, "val", "train", seed))
    return result


def pick_line(
    photos: list[Photo], pairs: Iterable[tuple[str, str]], split: dict[str, str], seed: int = SEED
) -> set[str]:
    """Tên các ảnh val đóng vai hàng sản xuất."""
    val = {p.name: p for p in photos if split[p.name] == "val"}
    waiting = defaultdict(list)
    for group in group_similar(val, [(a, b) for a, b in pairs if a in val and b in val]):
        waiting[val[group[0]].board, all(val[name].is_good for name in group)].append(group)
    return {name for name, part in divide(waiting, LINE_SHARE, "line", "compare", seed).items() if part == "line"}


def divide(waiting: dict[tuple, list[list[str]]], share: float, part: str, rest: str, seed: int) -> dict[str, str]:
    """Lấy ngẫu nhiên chừng share số ảnh của mỗi mục cho part, còn lại cho rest. Không xé nhóm nào."""
    rng = random.Random(seed)
    result = {}
    for key in sorted(waiting):
        groups = waiting[key]
        rng.shuffle(groups)
        target = round(share * sum(map(len, groups)))
        taken = 0
        for group in groups:
            # Chỉ nhận nhóm còn vừa chỗ, để một nhóm lớn không làm phần này phình ra.
            chosen = part if taken + len(group) <= target else rest
            taken += len(group) if chosen == part else 0
            result.update(dict.fromkeys(group, chosen))
    return result


def save_split(path: Path, split: dict[str, str], line: set[str]) -> None:
    def role(name: str) -> str:
        return ("line" if name in line else "compare") if split[name] == "val" else ""

    rows = [(name, part, role(name)) for name, part in sorted(split.items())]
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([("name", "split", "role"), *rows])


def load_split_file(path: Path) -> dict[str, tuple[str, str]]:
    """Trả về {tên ảnh: (tập, vai)}, vai chỉ có với ảnh val."""
    with open(path, newline="", encoding="utf-8") as f:
        return {row["name"]: (row["split"], row["role"]) for row in csv.DictReader(f)}
