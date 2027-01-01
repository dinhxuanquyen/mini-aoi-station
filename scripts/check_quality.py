"""Tìm ảnh hỏng, mờ, tối, trùng trong một tập ảnh.

python scripts/check_quality.py --split train            # ảnh DeepPCB
python scripts/check_quality.py --folder data/incoming/lo-06   # lô ảnh mới nhận

Luôn so thêm với val và test, vì ảnh trùng với hai tập này mà đem train thì điểm số cao giả.
"""

import argparse
import csv
import sys
from pathlib import Path

from _common import DATA_ROOT, STEP6_DIR
from aoi.data.dataset import load_split
from aoi.data.quality import QualityLimits, check_images, find_overlap
from aoi.data.split import load_train_val

NAMES = {"broken": "hỏng, không mở được", "blank": "trắng trơn hoặc đen kịt", "blurry": "mờ", "dark": "tối"}
IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".bmp"}


def deeppcb(split: str) -> list[tuple[str, Path]]:
    if split == "test":
        samples = load_split(DATA_ROOT, "test")
    else:
        samples = load_train_val(DATA_ROOT)[0 if split == "train" else 1]
    return [(s.name, s.test_path) for s in samples]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--split", choices=["train", "val", "test"])
    source.add_argument("--folder", type=Path)
    defaults = QualityLimits()
    parser.add_argument("--min-sharpness", type=float, default=defaults.min_sharpness)
    parser.add_argument("--min-brightness", type=float, default=defaults.min_brightness)
    parser.add_argument("--min-similarity", type=float, default=defaults.min_similarity)
    args = parser.parse_args()
    limits = QualityLimits(args.min_sharpness, args.min_brightness, args.min_similarity)

    if args.folder:
        label = args.folder.resolve().name
        paths = sorted(p for p in args.folder.rglob("*") if p.suffix.lower() in IMAGE_TYPES)
        images = [(p.relative_to(args.folder).as_posix(), p) for p in paths]
        if not images:
            sys.exit(f"Không có ảnh nào trong {args.folder}")
    else:
        label, images = args.split, deeppcb(args.split)

    report = check_images(images, limits)
    lines = [
        f"{label}: {len(images)} ảnh",
        f"Giới hạn: độ nét {limits.min_sharpness}, độ sáng {limits.min_brightness}, độ giống {limits.min_similarity}",
    ]
    for problem, name in NAMES.items():
        hit = [i.name for i in report.images if problem in i.problems]
        lines.append(
            f"Ảnh {name}: {len(hit)}" + (f" ({', '.join(hit[:10])}{', ...' if len(hit) > 10 else ''})" if hit else "")
        )
    groups = [("Cặp trùng trong tập này", report.pairs)]
    groups += [
        (f"Cặp trùng với {other}", find_overlap(images, deeppcb(other), limits))
        for other in ("val", "test")
        if other != args.split
    ]
    for title, pairs in groups:
        exact = sum(p.exact for p in pairs)
        lines.append(f"{title}: {exact} cặp giống hệt, {len(pairs) - exact} cặp gần giống")
        lines += [f"  {p.first} ~ {p.second} ({'giống hệt' if p.exact else p.similarity})" for p in pairs[:20]]

    STEP6_DIR.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    print(text)
    (STEP6_DIR / f"quality_{label}.txt").write_text(text + "\n", encoding="utf-8")
    with open(STEP6_DIR / f"quality_{label}.csv", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["name", "sharpness", "brightness", "problems"])
        writer.writerows([i.name, i.sharpness, i.brightness, " ".join(i.problems)] for i in report.images)


if __name__ == "__main__":
    main()
