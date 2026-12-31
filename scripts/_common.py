"""Đường dẫn dùng chung cho các script."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DATA_ROOT = ROOT / "data" / "DeepPCB"
REPORT_DIR = ROOT / "reports" / "step1"
