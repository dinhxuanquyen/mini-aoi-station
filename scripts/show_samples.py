"""Vẽ 12 ảnh mẫu có khung lỗi và một bảng phóng to từng loại lỗi cạnh ảnh chuẩn."""

import random

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from _common import DATA_ROOT, REPORT_DIR
from aoi.data.dataset import CLASS_NAMES, load_labels, load_split, read_gray, write_image
from aoi.data.defect_names import DEFECT_NAMES

SEED = 7
COLORS = {  # màu BGR
    1: (40, 40, 230),
    2: (230, 120, 0),
    3: (0, 150, 0),
    4: (200, 0, 200),
    5: (0, 130, 255),
    6: (170, 150, 0),
}
FONT = cv2.FONT_HERSHEY_SIMPLEX
# cv2.putText không vẽ được chữ Việt có dấu và chữ Trung, nên tiêu đề dùng font của máy (Windows, macOS, Linux).
LATIN_FONTS = ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf")
CHINESE_FONTS = (
    "msyh.ttc",
    "simsun.ttc",
    "PingFang.ttc",
    "STHeiti Medium.ttc",
    "NotoSansCJK-Regular.ttc",
    "wqy-zenhei.ttc",
)


def draw_boxes(gray, boxes):
    image = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    for b in boxes:
        color = COLORS[b.class_id]
        cv2.rectangle(image, (b.x1, b.y1), (b.x2, b.y2), color, 2)
        text = CLASS_NAMES[b.class_id]
        (w, h), _ = cv2.getTextSize(text, FONT, 0.6, 2)
        x = min(b.x1, 640 - w - 4)
        y = b.y1 - 4 if b.y1 > h + 8 else b.y2 + h + 6
        cv2.rectangle(image, (x, y - h - 4), (x + w + 4, y + 4), color, -1)
        cv2.putText(image, text, (x + 2, y), FONT, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    return image


def with_title(image, title):
    bar = np.full((34, image.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, title, (6, 24), FONT, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
    return with_bar(bar, image)


def with_bar(bar, image):
    return cv2.copyMakeBorder(np.vstack([bar, image]), 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=(90, 90, 90))


def load_font(names, size):
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise SystemExit(f"Máy chưa có font nào trong số: {', '.join(names)}")


def with_defect_title(image, class_id, sample_name):
    """Thêm tiêu đề ba thứ tiếng: Anh, Việt, Trung kèm phiên âm."""
    name = DEFECT_NAMES[class_id]
    latin, chinese = load_font(LATIN_FONTS, 19), load_font(CHINESE_FONTS, 23)
    bar = Image.new("RGB", (image.shape[1], 34), "white")
    draw = ImageDraw.Draw(bar)
    x = 6
    for text, font in (
        (f"{class_id} {name.en} | {name.vi} | ", latin),
        (name.zh, chinese),
        (f" {name.pinyin} | mẫu, kiểm tra ({sample_name})", latin),
    ):
        draw.text((x, 25), text, fill="black", font=font, anchor="ls")
        x += draw.textlength(text, font=font)
    return with_bar(np.asarray(bar), image)


def class_crop(sample, box, size=120, zoom=3):
    """Cắt cùng một vùng ở ảnh mẫu và ảnh kiểm tra, đặt cạnh nhau."""
    cx, cy = (box.x1 + box.x2) // 2, (box.y1 + box.y2) // 2
    x = min(max(cx - size // 2, 0), 640 - size)
    y = min(max(cy - size // 2, 0), 640 - size)
    crops = []
    for path in (sample.template_path, sample.test_path):
        crop = cv2.cvtColor(read_gray(path)[y : y + size, x : x + size], cv2.COLOR_GRAY2BGR)
        crop = cv2.resize(crop, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
        p1 = ((box.x1 - x) * zoom, (box.y1 - y) * zoom)
        p2 = ((box.x2 - x) * zoom, (box.y2 - y) * zoom)
        cv2.rectangle(crop, p1, p2, COLORS[box.class_id], 2)
        crops.append(crop)
    return np.hstack([crops[0], np.full((size * zoom, 6, 3), 90, np.uint8), crops[1]])


def main() -> None:
    pool = load_split(DATA_ROOT, "trainval")
    rng = random.Random(SEED)
    while True:  # chọn lại đến khi 12 ảnh có đủ 6 loại lỗi
        chosen = rng.sample(pool, 12)
        labels = [load_labels(s.label_path) for s in chosen]
        if {b.class_id for boxes in labels for b in boxes} == set(CLASS_NAMES):
            break

    tiles = [with_title(draw_boxes(read_gray(s.test_path), b), s.name) for s, b in zip(chosen, labels, strict=True)]
    sheet = np.vstack([np.hstack(tiles[i : i + 4]) for i in range(0, 12, 4)])
    write_image(REPORT_DIR / "12_anh_mau.png", sheet)

    crops = []
    for class_id in CLASS_NAMES:
        sample, box = next(
            (s, b) for s, boxes in zip(chosen, labels, strict=True) for b in boxes if b.class_id == class_id
        )
        crops.append(with_defect_title(class_crop(sample, box), class_id, sample.name))
    write_image(REPORT_DIR / "6_loai_loi.png", np.vstack([np.hstack(crops[i : i + 2]) for i in (0, 2, 4)]))
    print("12 ảnh:", ", ".join(s.name for s in chosen))


if __name__ == "__main__":
    main()
