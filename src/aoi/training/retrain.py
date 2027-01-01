"""Ghép ảnh QC đã sửa nhãn vào tập train để train lại.

Hai điều phải giữ, vì sai là điểm số đẹp giả:
  - không ảnh nào của tập test lọt vào train;
  - không ảnh nào của các nhóm dùng để so model cũ với mới lọt vào train.
Kiểm tra theo tên ảnh gốc và theo nội dung file, vì file có thể bị đổi tên.
"""

import hashlib
import json
import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from aoi.data.dataset import Box, Sample, load_labels, read_gray
from aoi.training.yolo_export import LineConverter, write_data_yaml


@dataclass(frozen=True)
class LabeledImage:
    """Một ảnh kèm nhãn đúng. source_name là ảnh DeepPCB gốc."""

    name: str
    path: Path
    source_name: str
    boxes: tuple[Box, ...]  # rỗng nghĩa là ảnh tốt, dạy model đừng báo nhầm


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


def from_sample(sample: Sample) -> LabeledImage:
    return LabeledImage(sample.name, sample.test_path, sample.name, tuple(load_labels(sample.label_path)))


def build_round(
    output: Path,
    train: list[Sample],
    added: list[LabeledImage],
    val: list[Sample],
    test: list[Sample],
    convert: LineConverter,
    hidden_class: int | None = None,
) -> RoundSummary:
    """Ghi bộ dữ liệu YOLO mới. val phải là các ảnh dùng để so model, test là tập chấm lần cuối.

    hidden_class: bỏ nhãn của một loại lỗi, để giả lập "nhà máy có loại lỗi mới mà model chưa từng học".
    """
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"Đã có {output}. Đặt tên khác để giữ lại bộ cũ")

    added, duplicates = drop_duplicates(added)
    learning = [from_sample(s) for s in train] + added
    check_no_leak(learning, [*val, *test])

    boxes = write_split(output, "train", learning, convert, hidden_class)
    write_split(output, "val", [from_sample(s) for s in val], convert, hidden_class)
    data_yaml = write_data_yaml(output)
    summary = RoundSummary(data_yaml, len(train), len(added), duplicates, len(val), boxes)
    manifest = {
        "base_images": summary.base_images,
        "hidden_class": hidden_class,
        "added": [{"name": a.name, "source": a.source_name, "boxes": len(a.boxes)} for a in added],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def drop_duplicates(images: list[LabeledImage]) -> tuple[list[LabeledImage], int]:
    """Cùng một ảnh lỗi có thể xuất hiện trên nhiều bảng. Chỉ giữ lần QC xem mới nhất, tức là phần tử cuối."""
    unique = {fingerprint(image.path): image for image in images}
    return list(unique.values()), len(images) - len(unique)


def check_no_leak(learning: Iterable[LabeledImage], held_out: list[Sample]) -> None:
    names = {s.name for s in held_out}
    contents = {fingerprint(s.test_path) for s in held_out}
    for image in learning:
        if image.source_name in names or fingerprint(image.path) in contents:
            raise LeakError(f"Ảnh {image.name} (gốc {image.source_name}) thuộc tập dùng để chấm điểm")


def write_split(
    output: Path, split: str, images: list[LabeledImage], convert: LineConverter, hidden_class: int | None
) -> int:
    image_dir, label_dir = output / "images" / split, output / "labels" / split
    image_dir.mkdir(parents=True)
    label_dir.mkdir(parents=True)
    total = 0
    for image in images:
        height, width = read_gray(image.path).shape
        kept = [b for b in image.boxes if b.class_id != hidden_class]
        lines = [convert(f"{b.x1} {b.y1} {b.x2} {b.y2} {b.class_id}", width, height) for b in kept]
        shutil.copyfile(image.path, image_dir / f"{image.name}{image.path.suffix}")
        (label_dir / f"{image.name}.txt").write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
        total += len(lines)
    return total
