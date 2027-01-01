"""Cho trạm chạy nhanh nhiều giờ giả lập, để trang thống kê có dữ liệu mà không phải ngồi chờ băng chuyền.

python scripts/seed_station.py --hours 24
"""

import argparse
import sys
import time

from _common import ROOT

sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import load_settings
from app.main import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--hours", type=float, default=24, help="số giờ giả lập, mặc định 24")
    args = parser.parse_args()

    settings = load_settings()
    conveyor = create_app(settings).state.services.conveyor
    count = round(args.hours * 60 / settings.line.minutes_per_board)
    print(f"Chạy {count} bảng vào {settings.station_dir}. Đang mở backend thì nên tắt trước.")
    start = time.perf_counter()
    for index in range(1, count + 1):
        conveyor.step()
        if index % 30 == 0 or index == count:
            left = (time.perf_counter() - start) / index * (count - index)
            print(f"  {index}/{count} bảng, còn khoảng {left:.0f} giây")


if __name__ == "__main__":
    main()
