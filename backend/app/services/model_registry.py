"""Các phiên bản model: tìm file trọng số, nạp model, đổi model và quay về bản cũ."""

import hashlib
import sqlite3
from pathlib import Path

from aoi.inspection.inspector import Inspector, build_inspector
from app.db import models

B1_NAME = "b1-so-mau"
# File YOLO gốc tải về để train tiếp và file chạy thử, không phải model của dự án.
IGNORED_PREFIXES = ("yolo", "smoke")


def sha256_of(path: Path) -> str:
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else _digest(file)


def _digest(file) -> str:  # Python 3.10 chưa có file_digest
    digest = hashlib.sha256()
    for block in iter(lambda: file.read(1 << 20), b""):
        digest.update(block)
    return digest.hexdigest()


class ModelError(Exception):
    """Model không dùng được, kèm lý do để hiện cho người dùng."""


class ModelRegistry:
    def __init__(self, model_dir: Path):
        self.model_dir = Path(model_dir)
        self._loaded: dict[int, Inspector] = {}

    def sync(self, db: sqlite3.Connection) -> None:
        """Ghi B1 và các file .pt mới vào cơ sở dữ liệu. Lần đầu thì B1 được dùng luôn."""
        known = {m["name"] for m in models.all_versions(db)}
        if B1_NAME not in known:
            models.add_version(db, B1_NAME, "b1", note="So với ảnh mẫu bằng OpenCV, không cần train")
        for file in sorted(self.model_dir.glob("*.pt")):
            if file.stem not in known and not file.stem.startswith(IGNORED_PREFIXES):
                models.add_version(db, file.stem, "b2", file.name, sha256_of(file))
        if models.active(db) is None:
            first = next(m for m in models.all_versions(db) if m["name"] == B1_NAME)
            models.activate(db, first["id"], "Mặc định khi cài đặt")

    def load(self, model: sqlite3.Row) -> Inspector:
        if model["id"] not in self._loaded:
            self._loaded[model["id"]] = self._build(model)
        return self._loaded[model["id"]]

    def _build(self, model: sqlite3.Row) -> Inspector:
        if model["method"] == "b1":
            return build_inspector("b1")
        weights = self.model_dir / model["weights_file"]
        if not weights.is_file():
            raise ModelError(f"Không thấy file {weights.name} trong thư mục models")
        if sha256_of(weights) != model["weights_sha256"]:
            raise ModelError(f"File {weights.name} đã bị thay nội dung. Hãy lưu model mới bằng tên khác")
        try:
            return build_inspector("b2", weights)
        except ImportError as error:
            raise ModelError('Chưa cài Ultralytics. Chạy: pip install -e ".[train]"') from error
