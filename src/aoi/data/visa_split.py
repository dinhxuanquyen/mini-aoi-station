"""Chia ảnh VisA thành train, val, test.

- test giữ đúng như tác giả chia, chỉ dùng để chấm lần cuối.
- val lấy 1/4 phần train của tác giả, chọn ngẫu nhiên theo từng loại bảng, ảnh tốt và ảnh lỗi riêng.
- Ảnh rất giống nhau có thể chụp cùng một mạch. Chúng phải nằm chung một tập; ảnh giống ảnh test thì bỏ hẳn.
"""

import csv
import random
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

from aoi.data.visa import Photo

VAL_SHARE = 0.25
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

    rng = random.Random(seed)
    for key in sorted(waiting):
        groups = waiting[key]
        rng.shuffle(groups)
        target = round(VAL_SHARE * sum(map(len, groups)))
        taken = 0
        for group in groups:
            # Chỉ nhận nhóm còn vừa chỗ, để một nhóm lớn không làm val phình ra.
            part = "val" if taken + len(group) <= target else "train"
            taken += len(group) if part == "val" else 0
            result.update(dict.fromkeys(group, part))
    return result


def save_split(path: Path, split: dict[str, str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([("name", "split"), *sorted(split.items())])


def load_split_file(path: Path) -> dict[str, str]:
    with open(path, newline="", encoding="utf-8") as f:
        return {row["name"]: row["split"] for row in csv.DictReader(f)}


def photos_in(photos: list[Photo], split: dict[str, str], part: str) -> list[Photo]:
    return [p for p in photos if split[p.name] == part]
