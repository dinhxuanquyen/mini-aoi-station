"""Đổi nhãn của dự án sang định dạng YOLO."""

from aoi.data.dataset import parse_label_line


def label_line_to_yolo(line: str, image_width: int, image_height: int) -> str:
    """Đổi dòng "x1 y1 x2 y2 loại" (pixel, loại từ 1) thành "loại x_tâm y_tâm rộng cao" (tỷ lệ 0 đến 1, loại từ 0).

    Ví dụ với ảnh 640 x 640: "160 320 480 640 3" -> "2 0.500000 0.750000 0.500000 0.500000".
    Dòng nhãn sai (thiếu số, loại lạ, khung ngược) thì báo ValueError.
    """
    box = parse_label_line(line)
    x_center = (box.x1 + box.x2) / 2 / image_width
    y_center = (box.y1 + box.y2) / 2 / image_height
    width = (box.x2 - box.x1) / image_width
    height = (box.y2 - box.y1) / image_height
    return f"{box.class_id - 1} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}"
