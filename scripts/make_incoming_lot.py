"""Tạo lô ảnh của phiếu việc số 6 vào data/assembly/incoming/. Ảnh lấy từ VisA rồi cố ý làm hỏng vài chỗ.

python scripts/make_incoming_lot.py
"""

import base64
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

from _common import ROOT, visa
from aoi.data.dataset import LabeledImage, read_image, write_image
from aoi.simulation.incidents import Incident, apply_to_image

CONFIG = ROOT / "configs" / "incoming_lot.yaml"


def file_name(camera: str, number: int) -> str:
    return f"{camera}_{number:04d}.jpg"


def make_lot(config: dict, train: list[LabeledImage], val: list[LabeledImage], folder: Path) -> int:
    """Mỗi camera chụp một loại bảng, ảnh nằm trong thư mục con mang tên loại bảng đó."""
    plan = json.loads(base64.b64decode(config["scenario"]))
    order = random.Random(config["seed"])
    place = {camera: folder / part["board"] for camera, part in config["cameras"].items()}
    sources = {}
    for camera, part in config["cameras"].items():
        from_train, from_val = ([i for i in images if i.board == part["board"]] for images in (train, val))
        numbers = range(1, part["count"] + 1)
        sources.update({(camera, n): i for n, i in zip(numbers, order.sample(from_train, len(numbers)), strict=True)})
        leaks = [n for name, n in plan["leak"] if name == camera]
        sources.update({(camera, n): i for n, i in zip(leaks, order.sample(from_val, len(leaks)), strict=True)})

    for (camera, number), source in sources.items():
        image = read_image(source.path)
        for kind in ("blur", "dark"):
            part = plan[kind]
            if camera != part["camera"] or not part["from"] <= number <= part["to"]:
                continue
            if kind == "blur":  # nặng dần theo thời gian
                done = (number - part["from"]) / (part["to"] - part["from"])
                image = cv2.GaussianBlur(image, (0, 0), part["start"] + done * (part["end"] - part["start"]))
            else:
                image = apply_to_image(image, Incident("lot", "dark", part["level"]), np.random.default_rng(0))
        write_image(place[camera] / file_name(camera, number), image)
    for camera, from_number, to_number in plan["copy"]:
        content = (place[camera] / file_name(camera, from_number)).read_bytes()
        (place[camera] / file_name(camera, to_number)).write_bytes(content)
    for camera, number in plan["broken"]:
        path = place[camera] / file_name(camera, number)
        path.write_bytes(path.read_bytes()[: path.stat().st_size // 2])
    return len(sources)


def main() -> None:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    folder = ROOT / "data" / "assembly" / "incoming" / config["name"]
    if folder.exists():
        sys.exit(f"Đã có {folder.relative_to(ROOT).as_posix()}. Muốn tạo lại thì xóa thư mục đó trước.")
    data = visa()
    count = make_lot(config, data.labeled("train"), data.labeled("val"), folder)
    print(f"Đã tạo {count} ảnh trong {folder.relative_to(ROOT).as_posix()}. Đề bài: docs/tickets/06-lo-anh-moi.md")


if __name__ == "__main__":
    main()
