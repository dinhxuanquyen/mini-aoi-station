"""Đọc sổ tay trong docs/handbook/ và cắt thành từng mục để dẫn nguồn."""

import re
from dataclasses import dataclass
from pathlib import Path

TITLE = re.compile(r"^# (SOP-\d+): (.+)$")


@dataclass(frozen=True)
class Passage:
    """Một mục ## của một quy trình. id ví dụ SOP-01#2 là mục thứ hai của SOP-01."""

    id: str
    title: str  # tên quy trình
    heading: str
    text: str
    file: str

    @property
    def label(self) -> str:
        return f"{self.id.split('#')[0]}, {self.title}, mục {self.heading}"


def parse_document(content: str, file: str) -> list[Passage]:
    lines = content.splitlines()
    first = TITLE.match(lines[0]) if lines else None
    if first is None:
        raise ValueError(f"{file}: dòng đầu phải có dạng '# SOP-12: Tên quy trình'")
    code, title = first.groups()
    passages = []
    for number, block in enumerate(re.split(r"^## ", content, flags=re.MULTILINE)[1:], start=1):
        heading, _, text = block.partition("\n")
        if not text.strip():
            raise ValueError(f"{file}: mục '{heading.strip()}' chưa có nội dung")
        passages.append(Passage(f"{code}#{number}", title.strip(), heading.strip(), text.strip(), file))
    if not passages:
        raise ValueError(f"{file}: chưa có mục ## nào")
    return passages


def load_handbook(folder: Path) -> list[Passage]:
    passages = []
    for path in sorted(Path(folder).glob("SOP-*.md")):
        passages += parse_document(path.read_text(encoding="utf-8"), path.name)
    ids = [p.id for p in passages]
    if repeated := {i for i in ids if ids.count(i) > 1}:
        raise ValueError(f"Mã quy trình bị dùng hai lần: {sorted(repeated)}")
    return passages
