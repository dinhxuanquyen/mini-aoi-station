import os
import subprocess
import sys

from app.core.config import ROOT


def test_every_script_loads_common_settings():
    for script in (ROOT / "scripts").glob("*.py"):
        if not script.name.startswith("_"):
            assert "from _common import" in script.read_text(encoding="utf-8"), script.name


def test_vietnamese_output_works_with_the_old_windows_encoding():
    result = subprocess.run(
        [sys.executable, "scripts/seed_station.py", "--help"],
        cwd=ROOT,
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    assert "giờ giả lập" in result.stdout.decode("utf-8")
