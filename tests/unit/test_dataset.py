import pytest

from aoi.data.dataset import Box, load_labels, load_split, parse_label_line


@pytest.mark.parametrize("line", ["10 20 30 40 3", "10,20,30,40,3", " 10 20 30 40 3 \n"])
def test_parse_accepts_space_and_comma(line):
    assert parse_label_line(line) == Box(10, 20, 30, 40, 3)


@pytest.mark.parametrize("line", ["10 20 30 40", "10 20 30 40 0", "10 20 30 40 7", "30 20 10 40 1"])
def test_parse_rejects_bad_line(line):
    with pytest.raises(ValueError):
        parse_label_line(line)


def test_load_labels_skips_blank_lines(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("1 2 3 4 1\n\n5 6 7 8 6\n", encoding="utf-8")
    assert load_labels(path) == [Box(1, 2, 3, 4, 1), Box(5, 6, 7, 8, 6)]


def test_load_split_maps_listed_name_to_real_files(tmp_path):
    pcb = tmp_path / "PCBData"
    pcb.mkdir()
    (pcb / "test.txt").write_text("g/1/001.jpg g/1_not/001.txt\n", encoding="utf-8")
    [sample] = load_split(tmp_path, "test")
    assert sample.test_path == pcb / "g/1/001_test.jpg"
    assert sample.template_path == pcb / "g/1/001_temp.jpg"
    assert sample.label_path == pcb / "g/1_not/001.txt"
