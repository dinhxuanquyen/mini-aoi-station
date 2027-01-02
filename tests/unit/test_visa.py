import numpy as np
import pytest

from aoi.data.dataset import Box, label_line, parse_label_line
from aoi.data.defect_names import DEFECT_NAMES
from aoi.data.similar_boards import similar_pairs
from aoi.data.visa import IGNORED, MASK_CODES, Photo, load_photos, mask_to_boxes
from aoi.data.visa_split import DROPPED, group_similar, load_split_file, make_split, pick_line, save_split


def mask_with(*areas):
    """areas: (mã lỗi, x1, y1, x2, y2)."""
    mask = np.zeros((200, 300), np.uint8)
    for code, x1, y1, x2, y2 in areas:
        mask[y1:y2, x1:x2] = code
    return mask


def test_every_mask_code_has_a_class_or_is_ignored():
    known = {name.en for name in DEFECT_NAMES.values()} | IGNORED
    assert all(set(codes.values()) <= known for codes in MASK_CODES.values())


def test_same_code_means_different_defects_on_different_boards():
    mask = mask_with((1, 10, 20, 60, 50))
    assert mask_to_boxes(mask, "pcb1")[0] == [Box(10, 20, 60, 50, 3)]  # bent
    assert mask_to_boxes(mask, "pcb4")[0] == [Box(10, 20, 60, 50, 6)]  # burnt gộp vào damage


def test_near_pieces_become_one_box_and_far_pieces_two():
    near = mask_with((2, 10, 10, 30, 30), (2, 36, 10, 60, 30))
    far = mask_with((2, 10, 10, 30, 30), (2, 90, 10, 120, 30))
    assert mask_to_boxes(near, "pcb1")[0] == [Box(10, 10, 60, 30, 2)]
    assert len(mask_to_boxes(far, "pcb1")[0]) == 2


def test_touching_areas_of_different_classes_stay_apart():
    labels, _ = mask_to_boxes(mask_with((2, 10, 10, 50, 50), (3, 50, 10, 90, 50)), "pcb1")
    assert sorted(b.class_id for b in labels) == [2, 4]


def test_ignored_classes_are_returned_without_a_class():
    labels, ignored = mask_to_boxes(mask_with((7, 10, 10, 50, 50), (3, 100, 10, 150, 50)), "pcb4")
    assert [b.class_id for b in labels] == [1]
    assert ignored == [Box(10, 10, 50, 50, 0)]


def test_drops_specks_and_rejects_unknown_codes():
    assert mask_to_boxes(mask_with((2, 10, 10, 14, 14)), "pcb1") == ([], [])
    with pytest.raises(ValueError, match="lạ"):
        mask_to_boxes(mask_with((5, 10, 10, 50, 50)), "pcb1")


def test_label_line_can_be_read_back():
    box = Box(1, 2, 30, 40, 6)
    assert parse_label_line(label_line(box)) == box


def test_loads_photos_of_the_four_boards_only(tmp_path):
    folder = tmp_path / "split_csv"
    folder.mkdir()
    (folder / "2cls_highshot.csv").write_text(
        "object,split,label,image,mask\n"
        "candle,train,normal,candle/Data/Images/Normal/0000.JPG,\n"
        "pcb1,train,normal,pcb1/Data/Images/Normal/0000.JPG,\n"
        "pcb1,test,anomaly,pcb1/Data/Images/Anomaly/000.JPG,pcb1/Data/Masks/Anomaly/000.png\n"
    )
    bad, good = load_photos(tmp_path)
    assert (bad.name, bad.is_good, bad.official_split) == ("pcb1_bad_000", False, "test")
    assert (good.name, good.is_good) == ("pcb1_good_0000", True)


def photos(count, split="train", start=0):
    return [Photo(f"pcb1_good_{i:04d}", "pcb1", f"{i}.JPG", None, split) for i in range(start, start + count)]


def test_grouping_is_transitive():
    assert group_similar("abcd", [("a", "b"), ("b", "c")]) == [["a", "b", "c"], ["d"]]


def test_split_keeps_official_test_and_takes_a_quarter_for_val():
    split = make_split(photos(40) + photos(10, "test", start=40), [])
    parts = list(split.values())
    assert (parts.count("train"), parts.count("val"), parts.count("test")) == (30, 10, 10)
    assert all(split[p.name] == "test" for p in photos(10, "test", start=40))


def test_similar_photos_never_cross_parts():
    all_photos = photos(40) + photos(2, "test", start=40)
    names = [p.name for p in all_photos]
    split = make_split(all_photos, [(names[0], names[40]), (names[1], names[2]), (names[2], names[3])])
    assert split[names[40]] == "test" and split[names[0]] == DROPPED
    assert split[names[1]] == split[names[2]] == split[names[3]]


def test_split_is_repeatable_and_survives_saving(tmp_path):
    split = make_split(photos(20), [])
    assert make_split(photos(20), []) == split
    val = [name for name, part in split.items() if part == "val"]
    save_split(tmp_path / "split.csv", split, {val[0]})
    loaded = load_split_file(tmp_path / "split.csv")
    assert {name: part for name, (part, _) in loaded.items()} == split
    assert loaded[val[0]] == ("val", "line") and loaded[val[1]] == ("val", "compare")


def test_production_photos_come_from_val_and_never_share_a_board_with_the_rest():
    all_photos = photos(60)
    split = dict.fromkeys([p.name for p in all_photos], "val") | {"pcb1_good_0000": "train"}
    names = [p.name for p in all_photos]
    line = pick_line(all_photos, [(names[1], names[2]), (names[2], names[3])], split)
    assert 18 <= len(line) <= 20 and names[0] not in line
    assert len({names[1], names[2], names[3]} & line) in (0, 3)


def test_dataset_gives_photos_with_labels_by_part(tiny_visa):
    sizes = {part: len(tiny_visa.photos(part)) for part in ("train", "val", "line", "compare", "test")}
    assert sizes == {"train": 7, "val": 11, "line": 8, "compare": 3, "test": 3}
    bad, *good = tiny_visa.labeled("compare")
    assert bad.boxes == (Box(220, 170, 260, 210, 1),) and bad.board == "pcb1" and not bad.is_good
    assert all(i.is_good and i.path.is_file() for i in good)


def test_split_file_keeps_production_and_comparison_apart(tiny_visa):
    line, compare = ({p.name for p in tiny_visa.photos(part)} for part in ("line", "compare"))
    assert not line & compare


def test_similar_pairs_compares_marks_not_the_common_board():
    rng = np.random.default_rng(0)
    board = rng.normal(0, 100, 500)  # phần giống nhau ở mọi ảnh, lớn hơn nét riêng nhiều
    own = rng.normal(0, 5, (6, 500))
    own[5] = own[0] + rng.normal(0, 1, 500)  # ảnh f chụp cùng mạch với ảnh a
    assert similar_pairs(list("abcdef"), board + own) == [("a", "f")]
