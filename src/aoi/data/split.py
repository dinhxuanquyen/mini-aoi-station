"""Chia 1.000 ảnh trainval thành train và val theo nhóm bảng mạch.

Ảnh trong cùng nhóm được cắt từ cùng loại bảng nên rất giống nhau. Nếu chia ngẫu nhiên
từng ảnh, val sẽ có bảng mà model đã gặp và điểm val cao giả.
500 ảnh test giữ nguyên, chỉ dùng để chấm lần cuối.
"""

from pathlib import Path

from aoi.data.dataset import Sample, load_split

VAL_GROUPS = frozenset({"group44000", "group50600", "group77000"})


def board_group(sample: Sample) -> str:
    """Tên nhóm bảng mạch, ví dụ PCBData/group77000/77000/77000012_test.jpg -> group77000."""
    return sample.test_path.parts[-3]


def load_train_val(data_root: Path) -> tuple[list[Sample], list[Sample]]:
    samples = sorted(load_split(data_root, "trainval"), key=lambda s: s.name)
    train = [s for s in samples if board_group(s) not in VAL_GROUPS]
    val = [s for s in samples if board_group(s) in VAL_GROUPS]
    return train, val


def load_part(data_root: Path, part: str) -> list[Sample]:
    """part là train, val hoặc test."""
    if part == "test":
        return load_split(data_root, "test")
    train, val = load_train_val(data_root)
    return {"train": train, "val": val}[part]
