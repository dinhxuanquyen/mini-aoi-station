"""Đường dẫn và cách in chữ dùng chung cho các script."""

import sys
from pathlib import Path

# Windows dùng bảng mã cũ, không có chữ Việt, khi kết quả in ra bị chuyển vào file hoặc chương trình khác.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT / "data" / "DeepPCB"
REPORT_DIR = ROOT / "reports" / "step1"
YOLO_ROOT = ROOT / "data" / "yolo"
YOLO_TEMPLATE_ROOT = ROOT / "data" / "yolo_template"
YOLO_CLEAN_ROOT = ROOT / "data" / "yolo_clean"
MODEL_DIR = ROOT / "models"
STEP2_DIR = ROOT / "reports" / "step2"
STEP3_DIR = ROOT / "reports" / "step3"
STEP6_DIR = ROOT / "reports" / "step6"
STEP7_DIR = ROOT / "reports" / "step7"

# Kiểm linh kiện và mối hàn, bộ ảnh VisA.
VISA_ROOT = ROOT / "data" / "VisA"
VISA_SPLIT = ROOT / "configs" / "visa_split.csv"
VISA_BOARDS = ROOT / "configs" / "assembly_boards.json"
GOLDEN_DIR = MODEL_DIR / "golden"
ASSEMBLY_DIR = ROOT / "reports" / "assembly"
