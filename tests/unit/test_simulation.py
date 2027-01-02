from dataclasses import replace
from datetime import datetime

import numpy as np
import pytest

from aoi.data.dataset import read_image
from aoi.simulation.board_maker import BoardPlan, make_board
from aoi.simulation.incidents import Incident, apply_to_image, shift_of


@pytest.fixture
def samples(tiny_visa):
    return tiny_visa.labeled("line")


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
    assert first == second


def test_defect_cells_hold_defect_photos_and_the_board_has_one_type(samples):
    other = [replace(i, board="pcb2") for i in samples]
    for seed in range(10):
        tiles = make_board(samples + other, BoardPlan(2, 3, 0.5), np.random.default_rng(seed))
        assert len({t.source.board for t in tiles}) == 1
        assert all(t.has_defect != t.source.is_good for t in tiles)


def test_board_needs_good_and_bad_photos(samples):
    with pytest.raises(ValueError):
        make_board([i for i in samples if i.is_good], BoardPlan(), np.random.default_rng(0))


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


@pytest.mark.parametrize("shape", [(100, 100), (100, 100, 3)])
def test_dark_fades_towards_one_corner(shape):
    image = np.full(shape, 255, np.uint8)
    dark = apply_to_image(image, Incident("x", "dark", level=0.5), np.random.default_rng(1))
    assert np.all(dark[0, 0] == 255) and dark[-1, -1] == pytest.approx(127, abs=1)


@pytest.mark.parametrize("kind", ["shift", "noise"])
def test_image_incidents_keep_size(samples, kind):
    image = read_image(samples[0].path)
    changed = apply_to_image(image, Incident("x", kind, level=6), np.random.default_rng(1))
    assert changed.shape == image.shape and changed.dtype == np.uint8 and not np.array_equal(changed, image)


def test_rejects_unknown_kind():
    with pytest.raises(ValueError):
        Incident("x", "fire")
