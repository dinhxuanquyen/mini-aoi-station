from aoi.monitoring.alerts import AlertConfig, HourCount, check_hours


def hours(*counts):
    return [HourCount(f"2027-01-04T{i:02d}", boards, flagged) for i, (boards, flagged) in enumerate(counts)]


def alerts(*counts, **config):
    return [c.hour[-2:] for c in check_hours(hours(*counts), AlertConfig(**config)) if c.alert]


def test_quiet_when_rate_is_stable():
    assert alerts((30, 5), (30, 4), (30, 6), (30, 5), (30, 3)) == []


def test_alerts_on_jump():
    assert alerts((30, 5), (30, 4), (30, 16), (30, 5)) == ["02"]


def test_first_hours_have_no_baseline():
    first, second = check_hours(hours((10, 9), (10, 9)), AlertConfig(min_baseline_boards=20))
    assert first.baseline is second.baseline is None
    assert not first.alert


def test_alerted_hour_does_not_raise_the_baseline():
    assert alerts((30, 3), (30, 3), (30, 20), (30, 20), (30, 20)) == ["02", "03", "04"]


def test_few_boards_need_stronger_evidence():
    # Cùng tỷ lệ 50%: 2 trên 4 chưa kết luận được, 20 trên 40 thì được.
    assert alerts((40, 6), (40, 6), (4, 2)) == []
    assert alerts((40, 6), (40, 6), (40, 20)) == ["02"]


def test_zero_defect_history_does_not_make_one_defect_an_alarm():
    assert alerts((30, 0), (30, 0), (30, 1)) == []


def test_hours_are_sorted_and_empty_hours_skipped():
    data = hours((30, 3), (0, 0), (30, 3))
    assert [c.hour[-2:] for c in check_hours(data[::-1])] == ["00", "02"]
