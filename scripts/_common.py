"""Đường dẫn dùng chung cho các script."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT / "data" / "DeepPCB"
REPORT_DIR = ROOT / "reports" / "step1"
