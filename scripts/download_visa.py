"""Tải bộ ảnh VisA (1,9 GB, giấy phép CC BY 4.0) và chỉ giải nén 4 loại bảng mạch vào data/VisA."""

import shutil
import tarfile
import urllib.request

from _common import VISA_ROOT
from aoi.data.visa import BOARDS

URL = "https://amazon-visual-anomaly.s3.us-west-2.amazonaws.com/VisA_20220922.tar"
SIZE = 1_929_840_640  # byte, đo ngày 2027-01-02
WANTED = (*BOARDS, "split_csv", "LICENSE-DATASET")


def main() -> None:
    if (VISA_ROOT / "LICENSE-DATASET").exists() and all((VISA_ROOT / b / "image_anno.csv").exists() for b in BOARDS):
        print(f"Đã có dữ liệu ở {VISA_ROOT}")
        return
    VISA_ROOT.mkdir(parents=True, exist_ok=True)
    archive = VISA_ROOT / "VisA.tar"
    if not archive.exists() or archive.stat().st_size != SIZE:
        print("Đang tải 1,9 GB, mất vài phút...")
        with urllib.request.urlopen(URL) as source, open(archive, "wb") as target:
            shutil.copyfileobj(source, target, 1 << 20)
    if archive.stat().st_size != SIZE:
        raise SystemExit(f"File tải về sai kích thước ({archive.stat().st_size} byte). Xóa {archive} rồi chạy lại.")
    with tarfile.open(archive) as tar:
        members = [m for m in tar if m.name.removeprefix("./").split("/")[0] in WANTED]
        tar.extractall(VISA_ROOT, members=members, filter="data")
    archive.unlink()
    print(f"Đã giải nén vào {VISA_ROOT}")


if __name__ == "__main__":
    main()
