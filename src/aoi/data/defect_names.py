"""Tên các loại lỗi bằng tiếng Anh, tiếng Việt và tiếng Trung. Nguồn: docs/defect-glossary.md, docs/assembly-dataset.md.

Trạm đang chạy vẫn dùng DEFECT_NAMES (bảng trần). ASSEMBLY_NAMES thay vào khi trạm chuyển sang kiểm linh kiện.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DefectName:
    en: str  # tên dùng trong code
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

# Lỗi linh kiện và mối hàn, gom từ bộ ảnh VisA. Mã vẫn từ 1 đến 6 như bảng trần.
ASSEMBLY_NAMES = {
    1: DefectName("missing", "thiếu linh kiện", "漏件", "lòujiàn"),
    2: DefectName("solder", "thiếc thừa, dính chân", "多锡/连锡", "duōxī/liánxī"),
    3: DefectName("bent", "cong chân, bẻ lệch", "引脚弯曲", "yǐnjiǎo wānqū"),
    4: DefectName("scratch", "xước", "刮伤", "guāshāng"),
    5: DefectName("extra", "vật lạ", "异物", "yìwù"),
    6: DefectName("damage", "linh kiện hỏng", "元件损坏", "yuánjiàn sǔnhuài"),
}
