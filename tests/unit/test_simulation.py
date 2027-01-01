from datetime import datetime

import numpy as np
import pytest

from aoi.data.dataset import read_gray
from aoi.data.split import load_train_val
from aoi.simulation.board_maker import BoardPlan, make_board
from aoi.simulation.good_board import count_parts, make_good_board
from aoi.simulation.incidents import Incident, apply_to_image, shift_of


@pytest.fixture
def samples(tiny_deeppcb):
    return load_train_val(tiny_deeppcb)[0]


def test_board_has_every_cell_once(samples):
    tiles = make_board(samples, BoardPlan(rows=2, cols=3), np.random.default_rng(1))
    assert [(t.row, t.col) for t in tiles] == [(r, c) for r in range(2) for c in range(3)]


def test_defect_rate_controls_boards(samples):
    rng = np.random.default_rng(1)
    plan = BoardPlan(rows=2, cols=3, defect_board_rate=0.0)
    assert not any(t.has_defect for t in make_board(samples, plan, rng))
    plan = BoardPlan(rows=2, cols=3, defect_board_rate=1.0, max_defect_tiles=2)
    assert 1 <= sum(t.has_defect for t in make_board(samples, plan, rng)) <= 2


def test_same_seed_gives_same_board(samples):
    first, second = (make_board(samples, BoardPlan(2, 3), np.random.default_rng(7)) for _ in range(2))
    assert all(np.array_equal(a.image, b.image) for a, b in zip(first, second, strict=True))


@pytest.mark.parametrize(("hour", "shift"), [(5, "night"), (6, "day"), (17, "day"), (18, "night"), (0, "night")])
def test_shift_boundaries(hour, shift):
    assert shift_of(datetime(2027, 1, 4, hour)) == shift


def test_incident_only_hits_its_station_shift_and_time():
    night = datetime(2027, 1, 4, 20)
    incident = Incident("x", "dark", stations=("ST-03",), shifts=("night",), start=datetime(2027, 1, 4, 19))
    assert incident.hits_board("ST-03", night)
    assert not incident.hits_board("ST-01", night)
    assert not incident.hits_board("ST-03", datetime(2027, 1, 4, 10))
    assert not incident.hits_board("ST-03", datetime(2027, 1, 4, 18, 30))


def test_dark_fades_towards_one_corner(samples):
    image = np.full((100, 100), 255, np.uint8)
    dark = apply_to_image(image, Incident("x", "dark", level=0.5), np.random.default_rng(1))
    assert dark[0, 0] == 255 and dark[-1, -1] == pytest.approx(127, abs=1)


@pytest.mark.parametrize("kind", ["shift", "noise"])
def test_image_incidents_keep_size(samples, kind):
    image = read_gray(samples[0].test_path)
    changed = apply_to_image(image, Incident("x", kind, level=6), np.random.default_rng(1))
    assert changed.shape == image.shape and changed.dtype == np.uint8 and not np.array_equal(changed, image)


def test_rejects_unknown_kind():
    with pytest.raises(ValueError):
        Incident("x", "fire")


def test_good_board_never_breaks_or_joins_traces():
    template = np.full((120, 120), 255, np.uint8)
    template[20:22, 10:110] = 0  # đường mạch chỉ rộng 2 pixel
    template[60:80, 10:110] = 0
    template[82:100, 10:110] = 0  # cách đường trên một khe 2 pixel
    template[110:113, 50:53] = 0  # chấm nhỏ
    for seed in range(30):
        good = make_good_board(template, np.random.default_rng(seed))
        assert count_parts(good) == count_parts(template)
        assert np.count_nonzero(good != template) > 0
