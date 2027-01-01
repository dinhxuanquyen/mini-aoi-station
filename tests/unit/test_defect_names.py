from aoi.data.dataset import CLASS_NAMES
from aoi.data.defect_names import DEFECT_NAMES


def test_original_deeppcb_names_are_unchanged():
    assert CLASS_NAMES == {1: "open", 2: "short", 3: "mousebite", 4: "spur", 5: "copper", 6: "pin-hole"}


def test_chinese_names_are_unique_chinese_characters():
    names = [d.zh for d in DEFECT_NAMES.values()]
    assert len(set(names)) == 6
    assert all("\u4e00" <= char <= "\u9fff" for name in names for char in name)


def test_display_shows_vietnamese_with_chinese():
    assert DEFECT_NAMES[1].display == "đứt mạch (开路)"
