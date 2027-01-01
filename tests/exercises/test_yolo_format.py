import re

import pytest

from aoi.data.yolo_format import label_line_to_yolo


@pytest.mark.parametrize(
    ("line", "width", "height", "expected"),
    [
        ("0 0 640 640 1", 640, 640, "0 0.500000 0.500000 1.000000 1.000000"),
        ("160 320 480 640 3", 640, 640, "2 0.500000 0.750000 0.500000 0.500000"),
        ("0 0 64 128 6", 640, 640, "5 0.050000 0.100000 0.100000 0.200000"),
        # Ảnh không vuông: dễ lộ lỗi chia nhầm chiều rộng với chiều cao.
        ("100 50 300 150 2", 1000, 500, "1 0.200000 0.200000 0.200000 0.200000"),
        # Nhãn thật trong DeepPCB: 00041000.txt, dòng đầu.
        ("466 441 493 470 3", 640, 640, "2 0.749219 0.711719 0.042187 0.045312"),
    ],
)
def test_converts_line(line, width, height, expected):
    result = label_line_to_yolo(line, width, height)
    assert re.fullmatch(r"\d( \d\.\d{6}){4}", result), f"Sai cách viết: {result!r}"
    assert result.split()[0] == expected.split()[0]
    # Cho phép lệch 1 ở chữ số cuối, do cách làm tròn.
    assert [float(v) for v in result.split()[1:]] == pytest.approx([float(v) for v in expected.split()[1:]], abs=1.1e-6)


@pytest.mark.parametrize("line", ["", "10 20 30 40", "10 20 30 40 0", "10 20 30 40 7", "30 20 10 40 1"])
def test_rejects_bad_line(line):
    with pytest.raises(ValueError):
        label_line_to_yolo(line, 640, 640)


def test_converting_back_gives_original_box():
    x1, y1, x2, y2 = 37, 101, 88, 163
    _, cx, cy, w, h = map(float, label_line_to_yolo(f"{x1} {y1} {x2} {y2} 4", 640, 480).split())
    back = [(cx - w / 2) * 640, (cy - h / 2) * 480, (cx + w / 2) * 640, (cy + h / 2) * 480]
    assert back == pytest.approx([x1, y1, x2, y2], abs=0.01)
