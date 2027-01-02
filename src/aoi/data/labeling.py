"""Lưu nhãn vẽ tay ở trang gán nhãn.

Mỗi ảnh một file JSON trong data/assembly/labeling/. Nhãn gốc của VisA không bị sửa và không bao giờ được trả ra,
vì bài tập là tự gán 20 ảnh rồi mới so với nhãn gốc.
"""

import json
import os
import random
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

from aoi.data.dataset import CLASS_NAMES, Box, LabeledImage, image_size
from aoi.data.visa import VisaDataset

PRACTICE_SEED = 2024
PRACTICE_COUNT = 20
MIN_SIDE = 3  # khung nhỏ hơn chừng này pixel thường là do bấm nhầm
NEW, DRAFT, APPROVED = "new", "draft", "approved"


@dataclass(frozen=True)
class LabelDoc:
    status: str
    boxes: list[Box]
    updated_at: str | None = None


def practice_images(data: VisaDataset) -> list[LabeledImage]:
    """20 ảnh lỗi để tập gán nhãn, lấy từ train nên không đụng tới val và test.

    Chỉ lấy ảnh không có loại lỗi bị bỏ qua, vì danh mục không có tên để gán cho chúng.
    """
    bad = [i for i in data.labeled("train") if i.boxes and not i.ignored]
    return random.Random(PRACTICE_SEED).sample(bad, min(PRACTICE_COUNT, len(bad)))


def check_boxes(boxes: list[Box], width: int, height: int) -> None:
    for number, b in enumerate(boxes, start=1):
        if b.class_id not in CLASS_NAMES:
            raise ValueError(f"Khung {number}: chưa chọn loại lỗi")
        if not (0 <= b.x1 and b.x2 <= width and 0 <= b.y1 and b.y2 <= height):
            raise ValueError(f"Khung {number}: nằm ngoài ảnh")
        if b.x2 - b.x1 < MIN_SIDE or b.y2 - b.y1 < MIN_SIDE:
            raise ValueError(f"Khung {number}: quá nhỏ hoặc bị ngược")


class LabelStore:
    def __init__(self, images: list[LabeledImage], folder: Path):
        self.images = {i.name: i for i in images}
        self.folder = Path(folder)

    def image(self, name: str) -> LabeledImage:
        """Chỉ nhận tên có trong danh sách, nên tên kiểu "../../.env" không đọc được gì."""
        if name not in self.images:
            raise KeyError(name)
        return self.images[name]

    def _path(self, name: str) -> Path:
        return self.folder / f"{self.image(name).name}.json"

    def load(self, name: str) -> LabelDoc:
        path = self._path(name)
        if not path.exists():
            return LabelDoc(NEW, [])
        data = json.loads(path.read_text(encoding="utf-8"))
        return LabelDoc(data["status"], [Box(**b) for b in data["boxes"]], data["updated_at"])

    def save(self, name: str, boxes: list[Box], approved: bool) -> LabelDoc:
        check_boxes(boxes, *image_size(self.image(name).path))
        doc = LabelDoc(APPROVED if approved else DRAFT, boxes, datetime.now(timezone.utc).isoformat(timespec="seconds"))
        path = self._path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Ghi ra file tạm rồi đổi tên: mất điện giữa chừng cũng không hỏng nhãn cũ.
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(asdict(doc), ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(temporary, path)
        return doc

    def approved(self) -> list[LabeledImage]:
        """Ảnh đã duyệt, kèm nhãn tự vẽ. Bản nháp bị bỏ qua, vì chưa ai chịu trách nhiệm là nó đúng."""
        docs = {name: self.load(name) for name in self.images}
        return [
            replace(image, boxes=tuple(docs[name].boxes))
            for name, image in self.images.items()
            if docs[name].status == APPROVED
        ]
