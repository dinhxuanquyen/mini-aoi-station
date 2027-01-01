"""Số đo TẠM của B2 trên tập val, trong lúc metrics.py chưa viết.

Hai nguồn, không nguồn nào thay được bảng so B1 với B2 của scripts/compare_methods.py:
  1. Bộ đo có sẵn của Ultralytics: khớp khi IoU >= 0,5 và đúng loại lỗi.
  2. Đếm "chạm" của coverage.py, áp dụng như nhau cho B1 và B2.
"""

import argparse
import statistics
import time

import numpy as np
import torch
import ultralytics

from _common import DATA_ROOT, MODEL_DIR, ROOT, STEP2_DIR, YOLO_ROOT, YOLO_TEMPLATE_ROOT
from aoi.data.dataset import CLASS_NAMES, load_labels, read_gray
from aoi.data.split import load_train_val
from aoi.evaluation.coverage import untouched
from aoi.inspection.template_compare import find_defects
from aoi.inspection.yolo_detector import TemplateYoloDetector, YoloDetector, keep_confident
from aoi.simulation.good_board import make_good_board

SEED = 2024


def count_touch(samples, inspect):
    missed = extra = total = found_total = 0
    times = []
    for s in samples:
        test, template, labels = read_gray(s.test_path), read_gray(s.template_path), load_labels(s.label_path)
        start = time.perf_counter()
        found = inspect(test, template)
        times.append((time.perf_counter() - start) * 1000)
        missed += len(untouched(labels, found))
        extra += len(untouched(found, labels))
        total += len(labels)
        found_total += len(found)
    rng = np.random.default_rng(SEED)
    false_boards = 0
    for s in samples:
        template = read_gray(s.template_path)
        false_boards += bool(inspect(make_good_board(template, rng), template))
    speed = f"{statistics.median(times[3:]):.1f} ms"
    return f"{missed} / {total} | {extra} / {found_total} | {false_boards} / {len(samples)} | {speed}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", default="v1", help="tên model trong models/")
    parser.add_argument("--conf", type=float, default=0.25, help="ngưỡng cho phần đếm chạm, mặc định của Ultralytics")
    parser.add_argument("--with-template", action="store_true", help="model được train kèm ảnh mẫu")
    args = parser.parse_args()
    weights = MODEL_DIR / f"{args.name}.pt"
    device = "0" if torch.cuda.is_available() else "cpu"

    data_root = YOLO_TEMPLATE_ROOT if args.with_template else YOLO_ROOT

    result = ultralytics.YOLO(str(weights)).val(
        data=str(data_root / "data.yaml"), device=device, plots=False, verbose=False,
        project=str(ROOT / "runs"), name=f"val_{args.name}", exist_ok=True,
    )  # fmt: skip
    _, val = load_train_val(DATA_ROOT)
    if args.with_template:
        detector = TemplateYoloDetector(weights, device, min_confidence=args.conf)
        b2 = count_touch(val, lambda test, template: keep_confident(detector.detect(test, template), args.conf))
    else:
        detector = YoloDetector(weights, device, min_confidence=args.conf)
        b2 = count_touch(val, lambda test, _: keep_confident(detector.detect(test), args.conf))
    b1 = count_touch(val, find_defects)

    box = result.box
    lines = [
        f"# Số đo tạm của B2, model `{args.name}`, {len(val)} ảnh val",
        "",
        "Precision và recall theo cách chấm của dự án (IoU > 0,33, hàm trong `metrics.py`): **chưa đo**.",
        "",
        f"## Bộ đo của Ultralytics {ultralytics.__version__}",
        "",
        "Khớp khi IoU >= 0,5 và đúng loại. Precision, recall lấy ở ngưỡng Ultralytics tự chọn (F1 cao nhất trên val),",
        "nên hơi lạc quan. mAP50 là điểm gộp mọi ngưỡng, từ 0 đến 1.",
        "",
        "| Loại | Precision | Recall | mAP50 | mAP50-95 |",
        "|---|---|---|---|---|",
        f"| tất cả | {box.mp:.3f} | {box.mr:.3f} | {box.map50:.3f} | {box.map:.3f} |",
    ]
    for i, class_index in enumerate(box.ap_class_index):
        p, r, ap50, ap = box.class_result(i)
        lines.append(f"| {CLASS_NAMES[int(class_index) + 1]} | {p:.3f} | {r:.3f} | {ap50:.3f} | {ap:.3f} |")
    lines += [
        "",
        "## Đếm chạm, B1 cạnh B2",
        "",
        "Chạm là giao nhau ít nhất 1 pixel, không xét loại. Dễ hơn IoU nên không phải precision, recall.",
        f"Ngưỡng tin cậy của B2 là {args.conf}, chưa phải ngưỡng Quyền chọn.",
        "",
        "Bảng ĐẠT giả lập là ảnh mẫu val được làm lệch và nhiễu nhẹ. Báo một khung trở lên là báo nhầm cả bảng.",
        "",
        "| Cách | Nhãn không được chạm | Khung không chạm nhãn nào | Bảng ĐẠT giả lập bị báo | Thời gian trung vị |",
        "|---|---|---|---|---|",
        f"| B1 so mẫu (CPU) | {b1} |",
        f"| B2 YOLO ({'GPU' if device == '0' else 'CPU'}) | {b2} |",
    ]
    text = "\n".join(lines) + "\n"
    print(text)
    target = STEP2_DIR / args.name / "so_do_tam_val.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
