from aoi.data.dataset import CLASS_NAMES
from aoi.data.defect_names import DEFECT_NAMES


def test_codes_are_fixed_because_labels_and_models_store_them():
    assert CLASS_NAMES == {1: "missing", 2: "solder", 3: "bent", 4: "scratch", 5: "extra", 6: "damage"}


def test_chinese_names_are_unique_chinese_characters():
    names = [d.zh for d in DEFECT_NAMES.values()]
    assert len(set(names)) == 6
    assert all("\u4e00" <= char <= "\u9fff" for name in names for char in name.replace("/", ""))


def test_display_shows_vietnamese_with_chinese():
    assert DEFECT_NAMES[1].display == "thiếu linh kiện (漏件)"
