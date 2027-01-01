import importlib.util
import sys

import pytest
import yaml

from app.core.config import ROOT
from app.db.connection import Database


@pytest.fixture
def script(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location("load_ticket", ROOT / "scripts" / "load_ticket.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop("_common", None)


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
