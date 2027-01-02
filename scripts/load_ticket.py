"""Nạp dữ liệu của một phiếu việc trong docs/tickets/ vào một thư mục trạm riêng.

python scripts/load_ticket.py 1

Dữ liệu trạm đang dùng trong data/assembly/station/ không bị đụng tới.
"""

import argparse
import base64
import json
import sys
from dataclasses import replace
from datetime import datetime

import yaml

from _common import ROOT

sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings, load_settings, parse_incident
from app.main import create_app

TICKETS = ROOT / "configs" / "tickets.yaml"


def load_ticket(settings: Settings, ticket: dict, number: int, show=print) -> None:
    """Chạy lại ca sản xuất của phiếu vào settings.station_dir."""
    incidents = [parse_incident(raw).incident for raw in json.loads(base64.b64decode(ticket["scenario"]))]
    minutes = ticket["minutes_per_board"]
    line = replace(
        settings.line, start_at=datetime.fromisoformat(ticket["start_at"]), minutes_per_board=minutes, seed=number
    )
    conveyor = create_app(replace(settings, line=line)).state.services.conveyor
    count = round(ticket["hours"] * 60 / minutes)
    for index in range(1, count + 1):
        conveyor.step(incidents)
        if index % 50 == 0 or index == count:
            show(f"  {index}/{count} bảng")
    # Ghi sau cùng: thiếu file này nghĩa là lần nạp bị ngắt giữa chừng.
    (settings.station_dir / "ticket.txt").write_text(f"phiếu {number}: {ticket['title']}\n", encoding="utf-8")


def main() -> None:
    tickets = yaml.safe_load(TICKETS.read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("number", type=int, choices=list(tickets), help="số phiếu")
    number = parser.parse_args().number

    folder = ROOT / "data" / "assembly" / "tickets" / f"{number:02d}"
    relative = folder.relative_to(ROOT).as_posix()
    if (folder / "ticket.txt").exists():
        print(f"Phiếu {number} đã có trong {relative}. Muốn làm lại từ đầu thì xóa thư mục đó rồi nạp lại.")
    elif folder.exists():
        sys.exit(f"{relative} đang dở vì lần nạp trước bị ngắt. Xóa thư mục đó rồi chạy lại.")
    else:
        print(f"Đang nạp phiếu {number}: {tickets[number]['title']}. Mất vài phút.")
        load_ticket(replace(load_settings(), station_dir=folder, ticket=None), tickets[number], number)
    print("\nMở phiếu bằng PowerShell (tắt backend đang chạy trước):")
    print(f'  $env:AOI_STATION_DIR = "{relative}"')
    print("  uvicorn app.main:create_app --factory --app-dir backend")
    print("Xong việc, quay lại dữ liệu trạm bình thường:  Remove-Item Env:AOI_STATION_DIR")


if __name__ == "__main__":
    main()
