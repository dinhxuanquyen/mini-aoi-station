"""Bộ VisA tí hon và trạm kiểm tra tạm, để test không cần tải dữ liệu thật."""

import csv
import json
from dataclasses import replace
from datetime import datetime

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from aoi.data.dataset import write_image
from aoi.data.visa import VisaDataset
from aoi.inspection import decision
from aoi.inspection.alignment import BoardAligner, shrink_area
from aoi.inspection.golden_compare import GoldenConfig, GoldenModel, learn_range, suspicion
from app.core.config import LineConfig, load_settings
from app.main import create_app

WIDTH, HEIGHT = 480, 360
AREA = (60, 60, 420, 300)
DEFECT = (220, 170, 260, 210)  # x1, y1, x2, y2 của mảng trắng có sẵn trong mọi ảnh lỗi của bộ tí hon

# Mỗi dòng: tập theo tác giả, tập và vai của dự án, số ảnh tốt, số ảnh lỗi.
PARTS = [("train", "train", "", 5, 2), ("train", "val", "compare", 2, 1), ("train", "val", "line", 6, 2)]
PARTS += [("test", "test", "", 2, 1)]


def board_photo() -> np.ndarray:
    """Một mạch giả có nhiều chi tiết không lặp lại, để căn được."""
    rng = np.random.default_rng(1)
    image = np.full((HEIGHT, WIDTH, 3), 40, np.uint8)
    cv2.rectangle(image, AREA[:2], AREA[2:], (150, 80, 20), -1)
    for _ in range(130):
        x, y = int(rng.integers(66, 395)), int(rng.integers(66, 275))
        w, h = (int(v) for v in rng.integers(5, 24, 2))
        cv2.rectangle(image, (x, y), (x + w, y + h), tuple(int(c) for c in rng.integers(0, 255, 3)), -1)
    return image


def moved(image: np.ndarray, angle: float, dx: float, dy: float) -> np.ndarray:
    matrix = cv2.getRotationMatrix2D((WIDTH / 2, HEIGHT / 2), angle, 1)
    matrix[:, 2] += (dx, dy)
    return cv2.warpAffine(image, matrix, (WIDTH, HEIGHT), borderValue=(40, 40, 40))


@pytest.fixture(scope="session")
def tiny_visa(tmp_path_factory):
    """Một loại mạch (pcb1). Ảnh nào cũng dịch khác nhau một chút, nên không có hai file giống hệt."""
    root = tmp_path_factory.mktemp("VisA")
    board, rows, split, counts = board_photo(), [], [], {"Normal": 0, "Anomaly": 0}
    for official, part, role, good, bad in PARTS:
        for kind in ["Normal"] * good + ["Anomaly"] * bad:
            number = counts[kind]
            counts[kind] += 1
            shift = (number % 5, number // 5 + 2 * (kind == "Anomaly"))
            photo, mask = moved(board, 0, *shift), ""
            if kind == "Anomaly":
                x1, y1, x2, y2 = DEFECT
                photo[y1:y2, x1:x2] = 255
                area = np.zeros((HEIGHT, WIDTH), np.uint8)
                area[y1:y2, x1:x2] = 4  # mã "missing" của pcb1
                mask = f"pcb1/Data/Masks/Anomaly/{number:03d}.png"
                write_image(root / mask, area)
            name = f"{number:04d}" if kind == "Normal" else f"{number:03d}"
            image = f"pcb1/Data/Images/{kind}/{name}.JPG"
            write_image(root / image, photo)
            rows.append(("pcb1", official, kind.lower(), image, mask))
            split.append((f"pcb1_{'bad' if mask else 'good'}_{name}", part, role))
    write_image(root / "pcb1.png", board)
    (root / "split_csv").mkdir()
    for path, header, lines in (
        (root / "split_csv" / "2cls_highshot.csv", ("object", "split", "label", "image", "mask"), rows),
        (root / "split.csv", ("name", "split", "role"), split),
    ):
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([header, *lines])
    spec = {"pcb1": {"reference": "pcb1.png", "body": AREA, "area": AREA}}
    (root / "boards.json").write_text(json.dumps(spec), encoding="utf-8")
    return VisaDataset(root, root / "split.csv")


@pytest.fixture(scope="session")
def golden_model():
    """B1 đã học từ vài bảng tốt của bộ tí hon."""
    board, area = board_photo(), shrink_area(AREA)
    aligner = BoardAligner(board)
    good = [aligner.align(moved(board, a, x, y)).image for a, x, y in [(0, 0, 0), (0, 3, 1), (0, 1, 2), (1, 2, 0)]]
    extra = [aligner.align(moved(board, a, x, y)).image for a, x, y in [(0, 4, 2), (0, 2, 1), (0.5, 1, 1)]]
    model = GoldenModel(*learn_range(good, area), area, limit=0.0)
    return replace(model, limit=max(float(suspicion(g, model, GoldenConfig()).max()) for g in extra) + 10)


@pytest.fixture
def station_settings(tiny_visa, golden_model, tmp_path):
    base = load_settings()
    golden_model.save(tmp_path / "models" / "golden" / "pcb1.npz")
    return replace(
        base,
        data_root=tiny_visa.root,
        split_file=tiny_visa.split_file,
        boards_file=tiny_visa.root / "boards.json",
        station_dir=tmp_path / "station",
        incoming_dir=tmp_path / "incoming",
        model_dir=tmp_path / "models",
        train_report_dir=tmp_path / "train-reports",
        ticket=None,
        llm=None,  # test không bao giờ gọi dịch vụ thật, kể cả khi máy có .env
        board=replace(base.board, rows=2, cols=2, defect_board_rate=1.0, max_defect_tiles=1),
        line=LineConfig(
            stations=("ST-01", "ST-02"),
            start_at=datetime(2027, 1, 4, 6),
            minutes_per_board=10,
            seconds_per_board=0.05,
            seed=1,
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
def broken_rules(monkeypatch):
    """Ba hàm quyết định đều bị lỗi. Trạm vẫn phải chạy, và không được cho tấm nào ĐẠT."""

    def broken(*_):
        raise RuntimeError("lỗi cố ý")

    for name in ("decide_image", "decide_board", "decide_after_qc"):
        monkeypatch.setattr(decision, name, broken)


class FixedRules:
    """Thay ba hàm quyết định bằng câu trả lời đặt sẵn, để test riêng phần gọi và lưu."""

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
