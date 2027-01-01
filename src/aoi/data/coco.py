"""Xuất nhãn sang COCO: một file JSON cho cả tập, nhiều công cụ gán nhãn và train đọc được.

Khác DeepPCB ở chỗ khung ghi là [x, y, rộng, cao] tính bằng pixel, không phải hai góc.
"""

import json
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from aoi.data.dataset import CLASS_NAMES, Box, Sample, load_labels, read_gray


def to_coco(samples: Iterable[Sample], image_root: Path, description: str) -> dict:
    """file_name được ghi tương đối so với image_root, để chép cả bộ sang máy khác vẫn dùng được."""
    images, annotations = [], []
    for image_id, sample in enumerate(samples, start=1):
        height, width = read_gray(sample.test_path).shape
        file_name = sample.test_path.relative_to(image_root).as_posix()
        images.append({"id": image_id, "file_name": file_name, "width": width, "height": height})
        for box in load_labels(sample.label_path):
            box_width, box_height = box.x2 - box.x1, box.y2 - box.y1
            annotations.append(
                {
                    "id": len(annotations) + 1,
                    "image_id": image_id,
                    "category_id": box.class_id,
                    "bbox": [box.x1, box.y1, box_width, box_height],
                    "area": box_width * box_height,
                    "iscrowd": 0,
                }
            )
    return {
        "info": {"description": description},
        "images": images,
        "annotations": annotations,
        "categories": [{"id": i, "name": name, "supercategory": "defect"} for i, name in CLASS_NAMES.items()],
    }


def write_coco(data: dict, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def read_coco(path: Path) -> dict[str, list[Box]]:
    """Đọc ngược về khung hai góc, theo tên file ảnh. Ảnh không có lỗi vẫn có mặt, với danh sách rỗng."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    names = {image["id"]: image["file_name"] for image in data["images"]}
    boxes = {name: [] for name in names.values()}
    for a in data["annotations"]:
        x, y, width, height = a["bbox"]
        boxes[names[a["image_id"]]].append(Box(x, y, x + width, y + height, a["category_id"]))
    return boxes


def differences(samples: Iterable[Sample], image_root: Path, path: Path) -> list[str]:
    """Tên các ảnh mà nhãn đọc lại không trùng nhãn gốc, kể cả ảnh bị thiếu. Danh sách rỗng là đạt."""
    exported = read_coco(path)
    return [
        s.name
        for s in samples
        # Thứ tự khung không quan trọng, nhưng hai khung giống hệt nhau vẫn phải còn đủ hai.
        if Counter(exported.get(s.test_path.relative_to(image_root).as_posix(), [None]))
        != Counter(load_labels(s.label_path))
    ]
