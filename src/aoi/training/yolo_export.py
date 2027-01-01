"""Xuất DeepPCB ra thư mục đúng khuôn mà Ultralytics YOLO đọc được.

    data/yolo/images/train/xxx.jpg   <->   data/yolo/labels/train/xxx.txt
    data/yolo/data.yaml              đường dẫn và tên 6 lớp

Ultralytics tìm file nhãn bằng cách đổi chữ "images" thành "labels" trong đường dẫn ảnh,
nên hai cây thư mục phải giống nhau. File này không tự đổi tọa độ mà nhận hàm đổi từ ngoài.
"""

import json
import shutil
from collections.abc import Callable
from pathlib import Path

import numpy as np

from aoi.data.dataset import CLASS_NAMES, Box, Sample, load_labels, read_gray, write_image

LineConverter = Callable[[str, int, int], str]
ImageMaker = Callable[[Sample], np.ndarray]


def export_split(
    samples: list[Sample], output: Path, split: str, convert: LineConverter, make_image: ImageMaker | None = None
) -> int:
    """Chép ảnh, ghi nhãn đã đổi, trả về số khung. Xóa bản xuất cũ của split này trước khi ghi.

    make_image tạo ảnh đầu vào khác thay cho ảnh kiểm tra gốc, xem aoi.inspection.fusion.
    """
    image_dir, label_dir = Path(output) / "images" / split, Path(output) / "labels" / split
    for folder in (image_dir, label_dir):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)

    total = 0
    for sample in samples:
        height, width = read_gray(sample.test_path).shape
        source = sample.label_path.read_text(encoding="utf-8").splitlines()
        lines = [convert(line, width, height) for line in source if line.strip()]
        if make_image:
            write_image(image_dir / f"{sample.name}.png", make_image(sample))  # PNG để không làm mờ kênh sai khác
        else:
            shutil.copyfile(sample.test_path, image_dir / f"{sample.name}.jpg")
        (label_dir / f"{sample.name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        total += len(lines)
    return total


def add_clean_images(samples: list[Sample], output: Path, split: str) -> int:
    """Thêm ảnh mẫu làm ví dụ bảng không có lỗi, với file nhãn rỗng. Gọi sau export_split."""
    for sample in samples:
        shutil.copyfile(sample.template_path, Path(output) / "images" / split / f"{sample.name}_clean.jpg")
        (Path(output) / "labels" / split / f"{sample.name}_clean.txt").write_text("", encoding="utf-8")
    return len(samples)


def write_data_yaml(output: Path) -> Path:
    """Ghi data.yaml. Lớp YOLO đánh số từ 0, mã DeepPCB đánh số từ 1."""
    output = Path(output).resolve()
    names = [f"  {class_id - 1}: {name}" for class_id, name in CLASS_NAMES.items()]
    # Chuỗi JSON cũng là chuỗi YAML hợp lệ, nên đường dẫn có dấu cách hay dấu tiếng Việt vẫn đọc đúng.
    path_line = f"path: {json.dumps(output.as_posix(), ensure_ascii=False)}"
    target = output / "data.yaml"
    target.write_text(
        "\n".join([path_line, "train: images/train", "val: images/val", "names:", *names]) + "\n",
        encoding="utf-8",
    )
    return target


def read_yolo_labels(path: Path, width: int, height: int) -> list[Box]:
    """Đọc ngược file nhãn YOLO về pixel, dùng để kiểm tra bản xuất."""
    boxes = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        class_id, cx, cy, w, h = line.split()
        cx, w = float(cx) * width, float(w) * width
        cy, h = float(cy) * height, float(h) * height
        corners = (round(v) for v in (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
        boxes.append(Box(*corners, class_id=int(class_id) + 1))
    return boxes


def wrong_labels(samples: list[Sample], output: Path, split: str) -> list[str]:
    """Tên các ảnh mà nhãn đọc ngược lại không trùng nhãn gốc. Danh sách rỗng là đạt."""
    wrong = []
    for sample in samples:
        height, width = read_gray(sample.test_path).shape
        exported = read_yolo_labels(Path(output) / "labels" / split / f"{sample.name}.txt", width, height)
        if exported != load_labels(sample.label_path):
            wrong.append(sample.name)
    return wrong
