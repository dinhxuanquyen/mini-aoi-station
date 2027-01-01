"""Bộ DeepPCB tí hon và trạm kiểm tra tạm, để test không cần tải dữ liệu thật."""

from dataclasses import replace
from datetime import datetime

import numpy as np
import pytest
from fastapi.testclient import TestClient

from aoi.data.dataset import write_image
from aoi.inspection import decision
from app.core.config import LineConfig, load_settings
from app.main import create_app

DEFECT = (88, 98, 112, 112)  # x1, y1, x2, y2 của lỗi có sẵn trong mọi ảnh kiểm tra của bộ tí hon


def template_image(offset: int, pad_width: int = 40) -> np.ndarray:
    image = np.full((200, 200), 255, np.uint8)
    image[:, 90:110] = 0
    image[20 + offset : 40 + offset, 20 : 20 + pad_width] = 0
    return image


@pytest.fixture(scope="session")
def tiny_deeppcb(tmp_path_factory):
    """3 nhóm: group20085 để train, group44000 để so model, group77000 là hàng sản xuất."""
    root = tmp_path_factory.mktemp("DeepPCB")
    lines = {"trainval": [], "test": []}
    # Mỗi nhóm một bề rộng chân hàn khác nhau, để không có hai ảnh giống hệt nhau như dữ liệu thật.
    for split, group, count, pad_width in [
        ("trainval", "20085", 3, 30),
        ("trainval", "44000", 3, 35),
        ("trainval", "77000", 4, 40),
        ("test", "12000", 2, 45),
    ]:
        for i in range(count):
            name = f"{group}{i:03d}"
            folder = root / "PCBData" / f"group{group}"
            template = template_image(i * 5, pad_width)
            test = template.copy()
            test[100:110, 90:110] = 255  # đứt mạch
            write_image(folder / group / f"{name}_temp.jpg", template)
            write_image(folder / group / f"{name}_test.jpg", test)
            label = folder / f"{group}_not" / f"{name}.txt"
            label.parent.mkdir(exist_ok=True)
            label.write_text(" ".join(map(str, DEFECT)) + " 1\n")
            lines[split].append(f"group{group}/{group}/{name}.jpg group{group}/{group}_not/{name}.txt")
    for split, rows in lines.items():
        (root / "PCBData" / f"{split}.txt").write_text("\n".join(rows) + "\n")
    return root


@pytest.fixture
def station_settings(tiny_deeppcb, tmp_path):
    base = load_settings()
    return replace(
        base,
        data_root=tiny_deeppcb,
        station_dir=tmp_path / "station",
        incoming_dir=tmp_path / "incoming",
        model_dir=tmp_path / "models",
        train_report_dir=tmp_path / "train-reports",
        ticket=None,
        llm=None,  # test không bao giờ gọi dịch vụ thật, kể cả khi máy có .env
        board=replace(base.board, rows=2, cols=3, defect_board_rate=1.0, max_defect_tiles=1),
        line=LineConfig(
            stations=("ST-01", "ST-02"),
            start_at=datetime(2027, 1, 4, 6),
            minutes_per_board=10,
            seconds_per_board=0.05,
            seed=1,
            production_groups=frozenset({"group77000"}),
        ),
    )


@pytest.fixture
def client(station_settings):
    with TestClient(create_app(station_settings)) as client:
        yield client


@pytest.fixture
def services(client):
    return client.app.state.services


@pytest.fixture
def no_rules(monkeypatch):
    """Ba hàm quyết định còn trống, dù Quyền đã viết xong hay chưa."""

    def empty(*_):
        raise NotImplementedError

    for name in ("decide_image", "decide_board", "decide_after_qc"):
        monkeypatch.setattr(decision, name, empty)


class FixedRules:
    """Thay ba hàm quyết định bằng câu trả lời đặt sẵn. Đây KHÔNG phải lời giải của bài tự viết 3."""

    def __init__(self, monkeypatch):
        self.calls = {"decide_image": [], "decide_board": [], "decide_after_qc": []}
        self.answers = dict.fromkeys(self.calls, decision.Verdict.REVIEW)
        for name in self.calls:
            monkeypatch.setattr(decision, name, self._rule(name))

    def _rule(self, name):
        def rule(*args):
            self.calls[name].append(args)
            return self.answers[name]

        return rule


@pytest.fixture
def fixed_rules(monkeypatch):
    return FixedRules(monkeypatch)
