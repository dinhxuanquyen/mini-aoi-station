"""Ghép ảnh QC đã sửa nhãn vào tập train để train lại.

Hai điều phải giữ, vì sai là điểm số đẹp giả:
  - không ảnh nào của tập test lọt vào train;
  - không ảnh nào dùng để so model cũ với mới lọt vào train.
Kiểm tra theo tên ảnh gốc và theo nội dung file, vì file có thể bị đổi tên.
"""

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from aoi.data.dataset import LabeledImage
from aoi.training.yolo_export import export_split, write_data_yaml


@dataclass(frozen=True)
class RoundSummary:
    data_yaml: Path
    base_images: int
    added_images: int
    duplicate_images: int
    val_images: int
    boxes: int


class LeakError(ValueError):
    """Ảnh dùng để chấm điểm lọt vào tập train."""


def fingerprint(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_round(
    output: Path,
    train: list[LabeledImage],
    added: list[LabeledImage],
    val: list[LabeledImage],
    test: list[LabeledImage],
    hidden_class: int | None = None,
) -> RoundSummary:
    """Ghi bộ dữ liệu YOLO mới. val phải là các ảnh dùng để so model, test là tập chấm lần cuối."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"Đã có {output}. Đặt tên khác để giữ lại bộ cũ")

    added, duplicates = drop_duplicates(added)
    learning = train + added
    check_no_leak(learning, [*val, *test])

    boxes = export_split(learning, output, "train", hidden_class)
    export_split(val, output, "val", hidden_class)
    summary = RoundSummary(write_data_yaml(output), len(train), len(added), duplicates, len(val), boxes)
    manifest = {
        "base_images": summary.base_images,
        "hidden_class": hidden_class,
        "added": [{"name": a.name, "source": a.source_name, "boxes": len(a.boxes)} for a in added],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def drop_duplicates(images: list[LabeledImage]) -> tuple[list[LabeledImage], int]:
    """Cùng một ảnh lỗi có thể xuất hiện trên nhiều tấm. Chỉ giữ lần QC xem mới nhất, tức là phần tử cuối."""
    unique = {fingerprint(image.path): image for image in images}
    return list(unique.values()), len(images) - len(unique)


def check_no_leak(learning: Iterable[LabeledImage], held_out: list[LabeledImage]) -> None:
    names = {i.source_name for i in held_out}
    contents = {fingerprint(i.path) for i in held_out}
    for image in learning:
        if image.source_name in names or fingerprint(image.path) in contents:
            raise LeakError(f"Ảnh {image.name} (gốc {image.source_name}) thuộc tập dùng để chấm điểm")
