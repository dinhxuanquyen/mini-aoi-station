"""Đường dẫn và cách in chữ dùng chung cho các script."""

import sys
from pathlib import Path

from aoi.data.visa import VisaDataset

# Windows dùng bảng mã cũ, không có chữ Việt, khi kết quả in ra bị chuyển vào file hoặc chương trình khác.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
VISA_ROOT = ROOT / "data" / "VisA"
VISA_SPLIT = ROOT / "configs" / "visa_split.csv"
VISA_BOARDS = ROOT / "configs" / "assembly_boards.json"
YOLO_ROOT = ROOT / "data" / "yolo"
MODEL_DIR = ROOT / "models"
GOLDEN_DIR = MODEL_DIR / "golden"
REPORTS = ROOT / "reports"
B1_DIR = REPORTS / "b1"
B2_DIR = REPORTS / "b2"
QUALITY_DIR = REPORTS / "quality"
LABELING_DIR = ROOT / "data" / "assembly" / "labeling"
ASSISTANT_DIR = REPORTS / "assistant"


def visa():
    return VisaDataset(VISA_ROOT, VISA_SPLIT)
