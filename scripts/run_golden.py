"""Đo B1 trên tập val. Chạy scripts/tune_golden.py trước."""

from _common import B1_DIR, visa
from _drawing import draw, sheet
from _methods import run_b1
from aoi.data.dataset import write_image
from aoi.data.defect_names import DEFECT_NAMES
from aoi.evaluation.coverage import untouched
from aoi.evaluation.model_check import summarize


def main() -> None:
    results = run_b1(visa().labeled("val"))
    s = summarize(results, 0.0)
    lines = [
        f"Ảnh val: {s['good_images']} tốt, {s['bad_images']} lỗi. Không căn được: {s['failed_images']}",
        f"Ảnh TỐT bị báo lỗi: {s['good_images_flagged']}/{s['good_images']}",
        f"Ảnh LỖI được báo đúng ít nhất một chỗ: {s['bad_images_caught']}/{s['bad_images']}",
        f"Nhãn không có khung nào chạm vào: {s['untouched_labels']}/{s['labels']}",
        "  theo loại: "
        + ", ".join(
            f"{n.en} {s['classes'][i]['untouched']}/{s['classes'][i]['labels']}" for i, n in DEFECT_NAMES.items()
        ),
        f"Khung không chạm nhãn nào: {s['extra_boxes']}/{s['found']}",
        f"Precision {s['precision']:.3f}, recall {s['recall']:.3f} (khớp khi IoU > 0,33)",
        f"Thời gian mỗi ảnh, không tính đọc file: trung vị {s['median_ms']:.0f} ms, chỉ CPU",
    ]
    text = "\n".join(lines)
    print(text)
    B1_DIR.mkdir(parents=True, exist_ok=True)
    (B1_DIR / "b1_eval.txt").write_text(text + "\n", encoding="utf-8")

    boxes = {r.image.name: [f.box for f in r.findings] for r in results}
    alarms = [r.image for r in results if r.image.is_good and boxes[r.image.name]]
    misses = [
        r.image
        for r in results
        if r.image.boxes and len(untouched(r.image.boxes, boxes[r.image.name])) == len(r.image.boxes)
    ]
    for name, images in (("b1_bao_nham.jpg", alarms[:: max(1, len(alarms) // 4)][:4]), ("b1_bo_sot.jpg", misses[:4])):
        if images:
            write_image(B1_DIR / name, sheet([draw(i, i.boxes, boxes[i.name]) for i in images]))


if __name__ == "__main__":
    main()
