"""Lưu nhãn vẽ tay ở trang gán nhãn (Bước 2b).

Mỗi ảnh một file JSON trong data/labeling/. Nhãn gốc của DeepPCB không bị sửa và không bao giờ được trả ra,
vì bài tập là tự gán 20 ảnh rồi mới so với nhãn gốc.
"""

import json
import os
import random
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

from aoi.data.dataset import CLASS_NAMES, Box, Sample, read_gray
from aoi.data.split import load_train_val

PRACTICE_SEED = 2024
PRACTICE_COUNT = 20
MIN_SIDE = 3  # khung nhỏ hơn chừng này pixel thường là do bấm nhầm
NEW, DRAFT, APPROVED = "new", "draft", "approved"


@dataclass(frozen=True)
class LabelDoc:
    status: str
    boxes: list[Box]
    updated_at: str | None = None


def practice_samples(data_root: Path) -> list[Sample]:
    """20 ảnh tập gán nhãn, lấy từ train nên không đụng tới val và test."""
    train, _ = load_train_val(data_root)
    return random.Random(PRACTICE_SEED).sample(train, PRACTICE_COUNT)


def check_boxes(boxes: list[Box], width: int, height: int) -> None:
    for number, b in enumerate(boxes, start=1):
        if b.class_id not in CLASS_NAMES:
            raise ValueError(f"Khung {number}: chưa chọn loại lỗi")
        if not (0 <= b.x1 and b.x2 <= width and 0 <= b.y1 and b.y2 <= height):
            raise ValueError(f"Khung {number}: nằm ngoài ảnh")
        if b.x2 - b.x1 < MIN_SIDE or b.y2 - b.y1 < MIN_SIDE:
            raise ValueError(f"Khung {number}: quá nhỏ hoặc bị ngược")


class LabelStore:
    def __init__(self, samples: list[Sample], folder: Path):
        self.samples = {s.name: s for s in samples}
        self.folder = Path(folder)

    def sample(self, name: str) -> Sample:
        """Chỉ nhận tên có trong danh sách, nên tên kiểu "../../.env" không đọc được gì."""
        if name not in self.samples:
            raise KeyError(name)
        return self.samples[name]

    def _path(self, name: str) -> Path:
        return self.folder / f"{self.sample(name).name}.json"

    def load(self, name: str) -> LabelDoc:
        path = self._path(name)
        if not path.exists():
            return LabelDoc(NEW, [])
        data = json.loads(path.read_text(encoding="utf-8"))
        return LabelDoc(data["status"], [Box(**b) for b in data["boxes"]], data["updated_at"])

    def save(self, name: str, boxes: list[Box], approved: bool) -> LabelDoc:
        height, width = read_gray(self.sample(name).test_path).shape
        check_boxes(boxes, width, height)
        doc = LabelDoc(APPROVED if approved else DRAFT, boxes, datetime.now(timezone.utc).isoformat(timespec="seconds"))
        path = self._path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Ghi ra file tạm rồi đổi tên: mất điện giữa chừng cũng không hỏng nhãn cũ.
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(asdict(doc), ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(temporary, path)
        return doc

    def approved_samples(self, output: Path) -> list[Sample]:
        """Ghi nhãn đã duyệt ra file kiểu DeepPCB trong output, để dùng chung đường xuất với nhãn gốc.

        Bản nháp bị bỏ qua, vì chưa ai chịu trách nhiệm là nó đúng.
        """
        output = Path(output)
        output.mkdir(parents=True, exist_ok=True)
        for old in output.glob("*.txt"):
            old.unlink()
        samples = []
        for name, sample in self.samples.items():
            doc = self.load(name)
            if doc.status != APPROVED:
                continue
            path = output / f"{name}.txt"
            path.write_text("".join(f"{b.x1} {b.y1} {b.x2} {b.y2} {b.class_id}\n" for b in doc.boxes), encoding="utf-8")
            samples.append(replace(sample, label_path=path))
        return samples
