"""Tên 6 loại lỗi bằng tiếng Anh, tiếng Việt và tiếng Trung. Nguồn: docs/defect-glossary.md."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DefectName:
    en: str  # tên gốc trong DeepPCB
    vi: str
    zh: str  # chữ giản thể
    pinyin: str

    @property
    def display(self) -> str:
        """Tên để hiện trên màn hình: tiếng Việt kèm tiếng Trung."""
        return f"{self.vi} ({self.zh})"


# Khóa là mã loại lỗi gốc của DeepPCB. Số 0 là nền, không dùng.
DEFECT_NAMES = {
    1: DefectName("open", "đứt mạch", "开路", "kāilù"),
    2: DefectName("short", "chập mạch", "短路", "duǎnlù"),
    3: DefectName("mousebite", "chuột cắn", "鼠咬", "shǔyǎo"),
    4: DefectName("spur", "gai đồng", "毛刺", "máocì"),
    5: DefectName("copper", "đồng thừa", "残铜", "cántóng"),
    6: DefectName("pin-hole", "lỗ kim", "针孔", "zhēnkǒng"),
}
