"""Tạo lô ảnh của phiếu việc số 6 vào data/incoming/. Ảnh lấy từ DeepPCB rồi cố ý làm hỏng vài chỗ.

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

from _common import DATA_ROOT, ROOT
from aoi.data.dataset import Sample, read_gray, write_image
from aoi.data.split import load_train_val
from aoi.simulation.incidents import Incident, apply_to_image

CONFIG = ROOT / "configs" / "incoming_lot.yaml"


def file_name(camera: str, number: int) -> str:
    return f"{camera}_{number:04d}.jpg"


def make_lot(config: dict, train: list[Sample], val: list[Sample], folder: Path) -> int:
    plan = json.loads(base64.b64decode(config["scenario"]))
    order = random.Random(config["seed"])
    slots = [(camera, n) for camera, count in config["cameras"].items() for n in range(1, count + 1)]
    sources = dict(zip(slots, order.sample(train, len(slots)), strict=True))
    leaks = [tuple(slot) for slot in plan["leak"]]
    sources.update(zip(leaks, order.sample(val, len(leaks)), strict=True))

    for (camera, number), sample in sources.items():
        image = read_gray(sample.test_path)
        for kind in ("blur", "dark"):
            part = plan[kind]
            if camera != part["camera"] or not part["from"] <= number <= part["to"]:
                continue
            if kind == "blur":  # nặng dần theo thời gian
                done = (number - part["from"]) / (part["to"] - part["from"])
                image = cv2.GaussianBlur(image, (0, 0), part["start"] + done * (part["end"] - part["start"]))
            else:
                image = apply_to_image(image, Incident("lot", "dark", part["level"]), np.random.default_rng(0))
        write_image(folder / file_name(camera, number), image)
    for from_camera, from_number, to_camera, to_number in plan["copy"]:
        content = (folder / file_name(from_camera, from_number)).read_bytes()
        (folder / file_name(to_camera, to_number)).write_bytes(content)
    for camera, number in plan["broken"]:
        path = folder / file_name(camera, number)
        path.write_bytes(path.read_bytes()[: path.stat().st_size // 2])
    return len(slots)


def main() -> None:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    folder = ROOT / "data" / "incoming" / config["name"]
    if folder.exists():
        sys.exit(f"Đã có {folder.relative_to(ROOT).as_posix()}. Muốn tạo lại thì xóa thư mục đó trước.")
    count = make_lot(config, *load_train_val(DATA_ROOT), folder)
    print(f"Đã tạo {count} ảnh trong {folder.relative_to(ROOT).as_posix()}. Đề bài: docs/tickets/06-lo-anh-moi.md")


if __name__ == "__main__":
    main()
