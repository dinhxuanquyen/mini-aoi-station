"""Tải DeepPCB về data/DeepPCB, đúng phiên bản đã kiểm tra ở Bước 1."""

import subprocess

from _common import DATA_ROOT

URL = "https://github.com/tangsanli5201/DeepPCB.git"
COMMIT = "08e98c4db5922613fb97176eb3d6497d48260cb1"


def main() -> None:
    if (DATA_ROOT / "PCBData").exists():
        print(f"Đã có dữ liệu ở {DATA_ROOT}")
        return
    DATA_ROOT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", URL, str(DATA_ROOT)], check=True)
    subprocess.run(["git", "-C", str(DATA_ROOT), "checkout", "--quiet", COMMIT], check=True)
    print(f"Đã tải xong: {DATA_ROOT}")


if __name__ == "__main__":
    main()
