import base64
import importlib.util
import json
import sys

import pytest
import yaml

from aoi.data.quality import check_images, find_overlap, images_in
from aoi.data.split import load_train_val
from app.core.config import ROOT
from app.db.connection import Database


@pytest.fixture
def load_script(monkeypatch):
    def load(name):
        monkeypatch.syspath_prepend(str(ROOT / "scripts"))
        spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    yield load
    sys.modules.pop("_common", None)


@pytest.fixture
def script(load_script):
    return load_script("load_ticket")


TICKETS = yaml.safe_load((ROOT / "configs" / "tickets.yaml").read_text(encoding="utf-8"))


@pytest.mark.parametrize("number", TICKETS)
def test_every_ticket_loads(script, station_settings, number):
    ticket = {**TICKETS[number], "hours": 0.2}
    script.load_ticket(station_settings, ticket, number, show=lambda _: None)
    with Database(station_settings.db_path).connect() as db:
        times = [r["captured_at"] for r in db.execute("SELECT captured_at FROM boards ORDER BY id")]
    assert len(times) == 3
    assert times[0] == ticket["start_at"]
    assert ticket["title"] in (station_settings.station_dir / "ticket.txt").read_text(encoding="utf-8")


def test_every_ticket_has_a_document_with_the_same_title():
    for number, ticket in TICKETS.items():
        [document] = (ROOT / "docs" / "tickets").glob(f"{number:02d}-*.md")
        assert document.read_text(encoding="utf-8").startswith(f"# Phiếu {number}: {ticket['title']}\n")


def test_incoming_lot_contains_exactly_the_planned_problems(load_script, tiny_deeppcb, tmp_path):
    plan = {
        "leak": [["camA", 1]],
        "blur": {"camera": "camB", "from": 1, "to": 2, "start": 1.5, "end": 2},
        "dark": {"camera": "camC", "from": 9, "to": 9, "level": 0.5},
        "copy": [],
        "broken": [["camA", 2]],
    }
    config = {"seed": 1, "cameras": {"camA": 2, "camB": 1}, "scenario": base64.b64encode(json.dumps(plan).encode())}
    train, val = load_train_val(tiny_deeppcb)
    assert load_script("make_incoming_lot").make_lot(config, train, val, tmp_path) == 3
    images = images_in(tmp_path)
    problems = {i.name: i.problems for i in check_images(images).images}
    assert problems == {"camA_0001.jpg": (), "camA_0002.jpg": ("broken",), "camB_0001.jpg": ("blurry",)}
    assert "camA_0001.jpg" in {p.first for p in find_overlap(images, [(s.name, s.test_path) for s in val])}
