"""Đường dẫn dùng chung cho các script."""

from pathlib import Path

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
