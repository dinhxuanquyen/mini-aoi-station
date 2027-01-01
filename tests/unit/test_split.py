from aoi.data.split import VAL_GROUPS, board_group, load_train_val


def test_split_keeps_each_board_group_on_one_side(tmp_path):
    pcb = tmp_path / "PCBData"
    pcb.mkdir()
    groups = ["group44000", "group20085", "group77000", "group00041"]
    lines = [f"{g}/{g[5:]}/{g[5:]}{i:03}.jpg {g}/{g[5:]}_not/{g[5:]}{i:03}.txt" for g in groups for i in range(3)]
    (pcb / "trainval.txt").write_text("\n".join(lines), encoding="utf-8")

    train, val = load_train_val(tmp_path)

    assert len(train) == 6 and len(val) == 6
    assert {board_group(s) for s in train} == {"group20085", "group00041"}
    assert {board_group(s) for s in val} <= VAL_GROUPS
