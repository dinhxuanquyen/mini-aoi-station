"""Chia tập, xuất nhãn khung và đếm bộ ảnh VisA.

Ghi: configs/visa_split.csv, data/VisA/labels/<bảng>/<tên ảnh>.txt, reports/assembly/step1/dataset_check.txt.
"""

from collections import Counter
from multiprocessing import Pool

import cv2
import numpy as np

from _common import ASSEMBLY_DIR, VISA_BOARDS, VISA_ROOT, VISA_SPLIT
from aoi.data.defect_names import ASSEMBLY_NAMES
from aoi.data.similar_boards import board_print, similar_pairs
from aoi.data.visa import BOARDS, label_line, load_boxes, load_photos, read_color
from aoi.data.visa_split import group_similar, make_split, save_split
from aoi.inspection.alignment import AlignmentError, BoardAligner, load_board_specs, shrink_area
from aoi.inspection.golden_compare import crop

PARTS = ("train", "val", "test", "dropped")


def start_worker() -> None:
    global ALIGNERS, SPECS
    cv2.setNumThreads(1)
    SPECS = load_board_specs(VISA_BOARDS)
    ALIGNERS = {b: BoardAligner(read_color(VISA_ROOT / s.reference)) for b, s in SPECS.items()}


def fingerprint(photo):
    """None nếu không căn được."""
    aligner = ALIGNERS[photo.board]
    try:
        image = aligner.align(read_color(VISA_ROOT / photo.image)).image
    except AlignmentError:
        return None
    return board_print(crop(image, shrink_area(SPECS[photo.board].body)))


def main() -> None:
    photos = load_photos(VISA_ROOT)
    with Pool(4, start_worker) as pool:
        prints = pool.map(fingerprint, photos, chunksize=16)
    failed = [p.name for p, v in zip(photos, prints, strict=True) if v is None]
    pairs = []
    for board in BOARDS:
        rows = [(p.name, v) for p, v in zip(photos, prints, strict=True) if p.board == board and v is not None]
        pairs += similar_pairs([n for n, _ in rows], np.stack([v for _, v in rows]))
    split = make_split(photos, pairs)
    save_split(VISA_SPLIT, split)

    images, boxes, ignored_only, sizes = Counter(), Counter(), 0, Counter()
    for photo in photos:
        if photo.is_good:
            continue
        labels, ignored = load_boxes(VISA_ROOT, photo)
        part = split[photo.name]
        ignored_only += not labels
        for class_id in {b.class_id for b in labels}:
            images[class_id, part] += 1
        boxes.update((b.class_id, part) for b in labels)
        sizes.update("nhỏ hơn 20 px" if min(b.x2 - b.x1, b.y2 - b.y1) < 20 else "từ 20 px" for b in labels)
        target = VISA_ROOT / "labels" / photo.board / f"{photo.name}.txt"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("".join(label_line(b) + "\n" for b in labels), encoding="utf-8")

    groups = [g for g in group_similar(split, pairs) if len(g) > 1]
    count = Counter((p.board, p.is_good, split[p.name]) for p in photos)
    lines = [
        f"Ảnh: {len(photos)}, tốt {sum(p.is_good for p in photos)}, lỗi {sum(not p.is_good for p in photos)}",
        f"Không căn được: {len(failed)} {failed}",
        f"Cặp ảnh rất giống nhau: {len(pairs)}, gom thành {len(groups)} nhóm, "
        f"nhóm lớn nhất {max(map(len, groups))} ảnh",
        "",
        "Ảnh tốt / ảnh lỗi theo tập:",
        *(
            f"  {part}: " + ", ".join(f"{b} {count[b, True, part]}/{count[b, False, part]}" for b in BOARDS)
            for part in PARTS
        ),
        "",
        "Ảnh có lỗi / khung lỗi theo loại:",
        *(
            f"  {i} {n.en}: " + ", ".join(f"{part} {images[i, part]}/{boxes[i, part]}" for part in PARTS)
            for i, n in ASSEMBLY_NAMES.items()
        ),
        f"Ảnh lỗi chỉ có loại bị bỏ qua (wrong place, dirt): {ignored_only}",
        f"Cạnh ngắn của khung: {dict(sizes)}",
    ]
    text = "\n".join(lines)
    print(text)
    report = ASSEMBLY_DIR / "step1" / "dataset_check.txt"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
