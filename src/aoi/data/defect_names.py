"""Tên các loại lỗi bằng tiếng Anh, tiếng Việt và tiếng Trung. Nguồn: docs/defect-glossary.md."""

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


# Gom từ tên lỗi của bộ ảnh VisA, xem docs/assembly-dataset.md. Số 0 là chưa biết loại, không dùng ở đây.
DEFECT_NAMES = {
    1: DefectName("missing", "thiếu linh kiện", "漏件", "lòujiàn"),
    2: DefectName("solder", "thiếc thừa, dính chân", "多锡/连锡", "duōxī/liánxī"),
    3: DefectName("bent", "cong chân, bẻ lệch", "脚歪", "jiǎowāi"),
    4: DefectName("scratch", "xước", "刮伤", "guāshāng"),
    5: DefectName("extra", "vật lạ", "异物", "yìwù"),
    6: DefectName("damage", "linh kiện hỏng", "损件", "sǔnjiàn"),
}
