"""Cố ý làm hỏng ảnh val rồi đếm xem công cụ bắt được bao nhiêu. Giới hạn đã chọn trên ảnh train.

Ảnh hỏng ở đây do máy tính tạo ra, không phải ảnh chụp hỏng thật.
"""

import cv2
import numpy as np

from _common import DATA_ROOT, STEP6_DIR
from aoi.data.dataset import read_gray
from aoi.data.quality import QualityLimits, check_image, thumbprint
from aoi.data.split import load_train_val
from aoi.simulation.incidents import Incident, apply_to_image

SEED = 2024


def blur(sigma):
    return lambda image, _: cv2.GaussianBlur(image, (0, 0), sigma)


def incident(kind, level):
    return lambda image, rng: apply_to_image(image, Incident(kind, kind, level), rng)


def jpeg(image, _):
    return cv2.imdecode(cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 50])[1], cv2.IMREAD_GRAYSCALE)


QUALITY_CASES = [
    ("Ảnh gốc", lambda image, _: image),
    ("Mờ rất nhẹ (sigma 0,8)", blur(0.8)),
    ("Mờ nhẹ (sigma 1)", blur(1)),
    ("Mờ rõ (sigma 2)", blur(2)),
    ("Tối dần về một góc, mất 30% sáng", incident("dark", 0.3)),
    ("Tối dần về một góc, mất 55% sáng", incident("dark", 0.55)),
    ("Tối đều, mất 50% sáng", lambda image, _: (image * 0.5).astype(np.uint8)),
    ("Nhiễu hạt (mức 42)", incident("noise", 42)),
    ("Lệch 6 pixel", incident("shift", 6)),
]
COPY_CASES = [
    ("Nén JPEG lại, chất lượng 50", jpeg),
    ("Tối đều, mất 50% sáng", lambda image, _: (image * 0.5).astype(np.uint8)),
    ("Mờ rõ (sigma 2)", blur(2)),
    ("Lệch 2 pixel", incident("shift", 2)),
    ("Lệch 6 pixel", incident("shift", 6)),
]


def main() -> None:
    limits = QualityLimits()
    images = [read_gray(s.test_path) for s in load_train_val(DATA_ROOT)[1]]
    rng = np.random.default_rng(SEED)
    lines = [f"{len(images)} ảnh val, hỏng do máy tính tạo ra", "", "| Ảnh | Bị báo mờ | Bị báo tối |", "|---|---|---|"]
    for name, damage in QUALITY_CASES:
        rows = [check_image(name, damage(image, rng), limits).problems for image in images]
        counts = [f"{sum(p in row for row in rows)}/{len(rows)}" for p in ("blurry", "dark")]
        lines.append(f"| {name} | {' | '.join(counts)} |")
    lines += ["", "| Bản sao đã bị sửa | Nhận ra là cùng ảnh |", "|---|---|"]
    prints = [thumbprint(image) for image in images]
    for name, damage in COPY_CASES:
        alike = [float(p @ thumbprint(damage(image, rng))) for p, image in zip(prints, images, strict=True)]
        lines.append(f"| {name} | {sum(a >= limits.min_similarity for a in alike)}/{len(alike)} |")
    text = "\n".join(lines)
    print(text)
    STEP6_DIR.mkdir(parents=True, exist_ok=True)
    (STEP6_DIR / "quality_eval.md").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
