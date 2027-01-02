"""Các phiên bản model: tìm file trọng số, nạp model, đổi model và quay về bản cũ."""

import hashlib
import json
import sqlite3
from pathlib import Path

from aoi.inspection.inspector import GoldenSetInspector, Inspector, YoloInspector
from app.core.config import Settings
from app.db import models

B1_NAME = "b1-so-bang-tot"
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
    def __init__(self, settings: Settings):
        self.settings = settings
        self.model_dir = settings.model_dir
        self.train_report_dir = settings.train_report_dir
        self._loaded: dict[int, Inspector] = {}

    def sync(self, db: sqlite3.Connection) -> None:
        """Ghi B1 và các file .pt mới vào cơ sở dữ liệu. Lần đầu thì B1 được dùng luôn."""
        known = {m["name"] for m in models.all_versions(db)}
        if B1_NAME not in known:
            models.add_version(db, B1_NAME, "b1", note="So màu với 300 bảng tốt cùng loại, không cần ảnh lỗi để học")
        for file in sorted(self.model_dir.glob("*.pt")):
            if file.stem not in known and not file.stem.startswith(IGNORED_PREFIXES):
                models.add_version(db, file.stem, "b2", file.name, sha256_of(file), self.describe(file.stem))
        if models.active(db) is None:
            first = next(m for m in models.all_versions(db) if m["name"] == B1_NAME)
            models.activate(db, first["id"], "Mặc định khi cài đặt")

    def describe(self, name: str) -> str:
        """Dữ liệu và cấu hình đã train, lấy từ train.json của lần train đó."""
        report = self.train_report_dir / name / "train.json"
        try:
            record = json.loads(report.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return "Không có bản ghi của lần train này"
        config = record.get("config", {})
        data, device = record.get("data", "không rõ"), record.get("device", "không rõ máy")
        return f"Dữ liệu {data}, tối đa {config.get('epochs', '?')} epoch, ảnh {config.get('imgsz', '?')}, {device}"

    def load(self, model: sqlite3.Row) -> Inspector:
        if model["id"] not in self._loaded:
            self._loaded[model["id"]] = self._build(model)
        return self._loaded[model["id"]]

    def _build(self, model: sqlite3.Row) -> Inspector:
        if model["method"] == "b1":
            try:
                return GoldenSetInspector(self.settings.golden_dir, self.settings.boards_file, self.settings.data_root)
            except FileNotFoundError as error:
                missing = Path(error.filename).name
                raise ModelError(f"B1 thiếu file {missing}. Chạy download_visa.py rồi tune_golden.py") from error
        weights = self.model_dir / model["weights_file"]
        if not weights.is_file():
            raise ModelError(f"Không thấy file {weights.name} trong thư mục models")
        if sha256_of(weights) != model["weights_sha256"]:
            raise ModelError(f"File {weights.name} đã bị thay nội dung. Hãy lưu model mới bằng tên khác")
        try:
            return YoloInspector(weights)
        except ImportError as error:
            raise ModelError('Chưa cài Ultralytics. Chạy: pip install -e ".[train]"') from error
