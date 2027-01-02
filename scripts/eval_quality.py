"""Cố ý làm hỏng ảnh val rồi đếm xem công cụ bắt được bao nhiêu. Giới hạn đã chọn trên ảnh train.

Ảnh hỏng ở đây do máy tính tạo ra, không phải ảnh chụp hỏng thật.
"""

from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from _common import QUALITY_DIR, visa
from aoi.data.dataset import read_image
from aoi.data.quality import QualityLimits, check_image, thumbprint
from aoi.simulation.incidents import Incident, apply_to_image

SEED = 2024
EVERY = 4  # lấy 1 trong 4 ảnh val cho nhanh


def blur(sigma):
    return lambda image, _: cv2.GaussianBlur(image, (0, 0), sigma)


def incident(kind, level):
    return lambda image, rng: apply_to_image(image, Incident(kind, kind, level), rng)


def jpeg(image, _):
    return cv2.imdecode(cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 50])[1], cv2.IMREAD_GRAYSCALE)


def half_light(image, _):
    return (image * 0.5).astype(np.uint8)


QUALITY_CASES = [
    ("Ảnh gốc", lambda image, _: image),
    ("Mờ nhẹ (sigma 1)", blur(1)),
    ("Mờ vừa (sigma 2)", blur(2)),
    ("Mờ rõ (sigma 4)", blur(4)),
    ("Tối dần về một góc, mất 30% sáng", incident("dark", 0.3)),
    ("Tối dần về một góc, mất 55% sáng", incident("dark", 0.55)),
    ("Tối đều, mất 50% sáng", half_light),
    ("Nhiễu hạt (mức 42)", incident("noise", 42)),
    ("Lệch 20 pixel", incident("shift", 20)),
]
COPY_CASES = [
    ("Nén JPEG lại, chất lượng 50", jpeg),
    ("Tối đều, mất 50% sáng", half_light),
    ("Mờ rõ (sigma 4)", blur(4)),
    ("Lệch 5 pixel", incident("shift", 5)),
    ("Lệch 20 pixel", incident("shift", 20)),
]


def half(image: np.ndarray) -> np.ndarray:
    return cv2.resize(image, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)


def inspect(job):
    """Mỗi ảnh đi qua mọi kiểu hỏng. Trả về các vấn đề bị báo, và độ giống của từng bản sao với ảnh gốc."""
    number, photo, limits = job
    rng = np.random.default_rng(SEED + number)
    image = read_image(photo.path, cv2.IMREAD_GRAYSCALE)
    problems = [check_image(photo.name, half(f(image, rng)), limits, photo.board).problems for _, f in QUALITY_CASES]
    original = thumbprint(half(image))
    return problems, [float(original @ thumbprint(half(f(image, rng)))) for _, f in COPY_CASES]


def main() -> None:
    limits = QualityLimits()
    photos = visa().labeled("val")[::EVERY]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(inspect, [(n, p, limits) for n, p in enumerate(photos)]))
    lines = [f"{len(photos)} ảnh val, hỏng do máy tính tạo ra", "", "| Ảnh | Bị báo mờ | Bị báo tối |", "|---|---|---|"]
    for case, (name, _) in enumerate(QUALITY_CASES):
        counts = [f"{sum(p in rows[case] for rows, _ in results)}/{len(photos)}" for p in ("blurry", "dark")]
        lines.append(f"| {name} | {' | '.join(counts)} |")
    lines += ["", "| Bản sao đã bị sửa | Nhận ra là cùng ảnh |", "|---|---|"]
    for case, (name, _) in enumerate(COPY_CASES):
        lines.append(f"| {name} | {sum(a[case] >= limits.min_similarity for _, a in results)}/{len(photos)} |")
    text = "\n".join(lines)
    print(text)
    QUALITY_DIR.mkdir(parents=True, exist_ok=True)
    (QUALITY_DIR / "quality_eval.md").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
