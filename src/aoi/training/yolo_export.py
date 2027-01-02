"""Xuất ảnh và nhãn ra thư mục đúng khuôn mà Ultralytics YOLO đọc được.

    data/yolo/images/train/xxx.jpg   <->   data/yolo/labels/train/xxx.txt
    data/yolo/data.yaml              đường dẫn và tên 6 lớp

Ultralytics tìm file nhãn bằng cách đổi chữ "images" thành "labels" trong đường dẫn ảnh,
nên hai cây thư mục phải giống nhau. Ảnh tốt có file nhãn rỗng.
"""

import json
import random
import shutil
from collections import defaultdict
from pathlib import Path

from aoi.data.dataset import CLASS_NAMES, Box, LabeledImage, image_size, label_line
from aoi.data.yolo_format import label_line_to_yolo


def pick_training(images: list[LabeledImage], good_per_board: int, seed: int) -> list[LabeledImage]:
    """Mọi ảnh lỗi, kèm một số ảnh tốt ngẫu nhiên của từng loại mạch.

    Lấy hết ảnh tốt thì ảnh lỗi chỉ còn 1 trên 10, train lâu mà model ít được thấy lỗi.
    """
    good = defaultdict(list)
    for image in images:
        if image.is_good:
            good[image.board].append(image)
    rng = random.Random(seed)
    chosen = [i for board in sorted(good) for i in rng.sample(good[board], min(good_per_board, len(good[board])))]
    return [i for i in images if i.boxes] + chosen


def export_split(images: list[LabeledImage], output: Path, split: str, hidden_class: int | None = None) -> int:
    """Chép ảnh, ghi nhãn đã đổi, trả về số khung. Xóa bản xuất cũ của split này trước khi ghi.

    hidden_class: bỏ nhãn của một loại lỗi, để giả lập "nhà máy có loại lỗi mới mà model chưa từng học".
    """
    image_dir, label_dir = Path(output) / "images" / split, Path(output) / "labels" / split
    for folder in (image_dir, label_dir):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)

    total = 0
    for image in images:
        size = image_size(image.path)
        lines = [label_line_to_yolo(label_line(b), *size) for b in image.boxes if b.class_id != hidden_class]
        shutil.copyfile(image.path, image_dir / f"{image.name}{image.path.suffix.lower()}")
        (label_dir / f"{image.name}.txt").write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
        total += len(lines)
    return total


def write_data_yaml(output: Path) -> Path:
    """Ghi data.yaml. Lớp YOLO đánh số từ 0, mã của dự án đánh số từ 1."""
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


def wrong_labels(images: list[LabeledImage], output: Path, split: str) -> list[str]:
    """Tên các ảnh mà nhãn đọc ngược lại không trùng nhãn gốc. Danh sách rỗng là đạt."""
    return [
        i.name
        for i in images
        if read_yolo_labels(Path(output) / "labels" / split / f"{i.name}.txt", *image_size(i.path)) != list(i.boxes)
    ]
