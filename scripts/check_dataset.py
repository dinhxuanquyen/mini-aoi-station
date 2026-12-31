"""Đếm và kiểm tra DeepPCB. In kết quả và ghi reports/step1/dataset_check.txt."""

import hashlib
from collections import Counter

import cv2
import numpy as np

from _common import DATA_ROOT, REPORT_DIR
from aoi.data.dataset import CLASS_NAMES, load_labels, load_split, read_gray


def main() -> None:
    lines = []
    splits = {name: load_split(DATA_ROOT, name) for name in ("trainval", "test")}
    samples = [s for group in splits.values() for s in group]

    for name, group in splits.items():
        lines.append(f"{name}: {len(group)} cặp ảnh")
    overlap = {s.name for s in splits["trainval"]} & {s.name for s in splits["test"]}
    lines.append(f"Ảnh nằm ở cả trainval và test: {len(overlap)}")

    missing = [p for s in samples for p in (s.test_path, s.template_path, s.label_path) if not p.exists()]
    lines.append(f"File thiếu: {len(missing)}")
    used = {s.template_path for s in samples}
    extra = [p.name for p in (DATA_ROOT / "PCBData").rglob("*_temp.jpg") if p not in used]
    lines.append(f"Ảnh mẫu thừa, không có ảnh kiểm tra đi kèm: {extra}")

    classes, per_image, sizes, channels, outside = Counter(), [], Counter(), Counter(), 0
    for s in samples:
        boxes = load_labels(s.label_path)
        height, width = read_gray(s.test_path).shape
        raw = cv2.imdecode(np.fromfile(str(s.test_path), dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        channels["ảnh màu" if raw.ndim == 3 else "ảnh xám"] += 1
        sizes[f"{width}x{height}"] += 1
        per_image.append(len(boxes))
        classes.update(b.class_id for b in boxes)
        outside += sum(b.x1 < 0 or b.y1 < 0 or b.x2 > width or b.y2 > height for b in boxes)
    lines.append(f"Kích thước ảnh kiểm tra: {dict(sizes)}, {dict(channels)}")
    lines.append(f"Tổng khung lỗi: {sum(classes.values())}")
    for class_id, name in CLASS_NAMES.items():
        lines.append(f"  {class_id} {name}: {classes[class_id]}")
    lines.append(
        f"Số lỗi mỗi ảnh: ít nhất {min(per_image)}, nhiều nhất {max(per_image)}, "
        f"trung bình {np.mean(per_image):.2f}; ảnh không có lỗi: {per_image.count(0)}"
    )
    lines.append(f"Khung nằm ngoài ảnh: {outside}")

    hashes = Counter(hashlib.md5(s.test_path.read_bytes()).hexdigest() for s in samples)
    lines.append(f"Ảnh kiểm tra trùng y hệt: {sum(n - 1 for n in hashes.values())}")
    boards = {k: {s.test_path.parts[-3] for s in v} for k, v in splits.items()}
    lines.append(f"Nhóm bảng mạch chỉ có trong test: {sorted(boards['test'] - boards['trainval'])}")

    text = "\n".join(lines)
    print(text)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "dataset_check.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
