"""So nhãn Quyền tự gán với nhãn gốc DeepPCB. Chỉ tính ảnh đã bấm Duyệt.

Dùng luật chạm: bỏ sót là nhãn gốc không có khung nào chạm, vẽ thừa là khung không chạm nhãn gốc nào.
Nhãn gốc cũng do người gán. Chỗ hai bên khác nhau đáng xem lại, chưa chắc bên nào sai.
"""

import sys

from _common import DATA_ROOT, ROOT
from aoi.data.dataset import CLASS_NAMES, load_labels
from aoi.data.labeling import APPROVED, LabelStore, practice_samples
from aoi.evaluation.error_review import EXTRA, MISSED, WRONG_CLASS, find_mistakes
from aoi.inspection.yolo_detector import Detection


def main() -> None:
    store = LabelStore(practice_samples(DATA_ROOT), ROOT / "data" / "labeling")
    approved = [(name, doc) for name in store.samples if (doc := store.load(name)).status == APPROVED]
    if not approved:
        sys.exit("Chưa có ảnh nào được duyệt ở trang gán nhãn.")

    totals = dict.fromkeys((MISSED, EXTRA, WRONG_CLASS), 0)
    total_labels = 0
    for name, doc in approved:
        labels = load_labels(store.samples[name].label_path)
        total_labels += len(labels)
        for m in find_mistakes(labels, [Detection(b, 1.0) for b in doc.boxes]):
            totals[m.kind] += 1
            original = CLASS_NAMES[m.label_class] if m.label_class else "-"
            mine = CLASS_NAMES[m.guess.box.class_id] if m.guess else "-"
            print(f"{name}  {m.kind:9} nhãn gốc: {original:10} bạn: {mine:10} tại ({m.box.x1}, {m.box.y1})")
    print(f"\n{len(approved)}/{len(store.samples)} ảnh đã duyệt, {total_labels} nhãn gốc.")
    print(", ".join(f"{kind} {count}" for kind, count in totals.items()))


if __name__ == "__main__":
    main()
