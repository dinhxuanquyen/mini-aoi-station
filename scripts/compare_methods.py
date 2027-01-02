"""Bảng so B1, B2 và dùng cả hai, trên cùng một tập ảnh.

python scripts/compare_methods.py --name v1 --conf 0.25                # xem trên tập val
python scripts/compare_methods.py --name v1 --conf 0.25 --split test   # chấm lần cuối, chỉ chạy khi đã chốt

Thay 0.25 bằng ngưỡng đã chọn từ tune_b2.py.
"""

import argparse
from dataclasses import replace

import numpy as np

from _common import REPORTS, visa
from _methods import run_b1, run_b2, save_boxes
from aoi.data.defect_names import DEFECT_NAMES
from aoi.evaluation.model_check import Inspected, summarize

SEED, PANELS, PANEL_SIZE = 2024, 4000, 8


def both(b1: Inspected, b2: Inspected) -> Inspected:
    """Gộp khung của hai cách. Một trong hai báo là đủ để đưa cho người xem."""
    return replace(b2, findings=b1.findings + b2.findings, ms=b1.ms + b2.ms, failed=b1.failed)


def good_panels_held(results: list[Inspected], conf: float) -> float:
    """Phần tấm gồm 8 mạch tốt cùng loại bị giữ lại, khi bốc ngẫu nhiên 4.000 tấm từ kết quả từng ảnh."""
    flags = {}
    for r in results:
        if r.image.is_good:
            held = r.failed or any(f.confidence is None or f.confidence >= conf for f in r.findings)
            flags.setdefault(r.image.board, []).append(held)
    rng = np.random.default_rng(SEED)
    boards = sorted(flags)
    picks = (flags[boards[i % len(boards)]] for i in range(PANELS))
    return sum(any(rng.choice(f, PANEL_SIZE, replace=False)) for f in picks) / PANELS


def percent(value: float) -> str:
    return f"{value * 100:.1f}%".replace(".", ",")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="tên model trong models/")
    parser.add_argument("--conf", type=float, required=True, help="ngưỡng tin cậy đã chọn trên tập val")
    parser.add_argument("--split", choices=["val", "test"], default="val")
    args = parser.parse_args()

    images = visa().labeled(args.split)
    b1, b2 = run_b1(images), run_b2(args.name, images)
    methods = {"B1 so bảng tốt": b1, f"B2 YOLO `{args.name}`": b2}
    methods["Cả hai"] = [both(x, y) for x, y in zip(b1, b2, strict=True)]
    scores = {name: summarize(results, args.conf) for name, results in methods.items()}

    lines = [
        f"# So các cách kiểm tra trên tập {args.split}",
        "",
        f"{len(images)} ảnh, ngưỡng {args.conf}. Khớp khi IoU > 0,33, chỉ chấm vị trí.",
        "",
        "| Cách | Precision | Recall | Ảnh lỗi bắt được | Ảnh tốt bị báo | Tấm 8 mạch tốt bị giữ | Thời gian |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, s in scores.items():
        lines.append(
            f"| {name} | {percent(s['precision'])} | {percent(s['recall'])} "
            f"| {s['bad_images_caught']} / {s['bad_images']} | {s['good_images_flagged']} / {s['good_images']} "
            f"| {percent(good_panels_held(methods[name], args.conf))} | {s['median_ms']:.0f} ms |"
        )
    s1, s2, s3 = scores.values()
    lines += [
        "",
        "Nhãn không có khung nào chạm vào, theo loại lỗi. Hai cột cuối chấm YOLO cả vị trí lẫn loại.",
        "",
        "| Loại | Số nhãn | B1 sót | B2 sót | Cả hai sót | B2 precision | B2 recall |",
        "|---|---|---|---|---|---|---|",
    ]
    for i, name in DEFECT_NAMES.items():
        c1, c2, c3 = (s["classes"][i] for s in (s1, s2, s3))
        lines.append(
            f"| {name.vi} | {c2['labels']} | {c1['untouched']} | {c2['untouched']} | {c3['untouched']} "
            f"| {percent(c2['precision'] or 0)} | {percent(c2['recall'])} |"
        )
    lines += [
        "",
        "Ảnh lỗi bắt được: có ít nhất một khung chạm nhãn. Thời gian là trung vị mỗi ảnh, không tính đọc file.",
        f"Tấm 8 mạch: bốc ngẫu nhiên {PANELS} tấm từ các ảnh tốt cùng loại, chỉ cần một mạch bị báo là giữ cả tấm.",
    ]
    text = "\n".join(lines) + "\n"
    print(text)
    folder = REPORTS / "compare"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{args.name}_{args.split}.md").write_text(text, encoding="utf-8")
    save_boxes(b1, folder / f"b1_{args.split}.csv")
    save_boxes(b2, folder / f"{args.name}_{args.split}.csv")


if __name__ == "__main__":
    main()
