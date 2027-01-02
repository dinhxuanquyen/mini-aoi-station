"""Băng chuyền giả lập: cứ vài giây đưa một bảng vào trạm, chụp, kiểm tra, lưu."""

import logging
import threading
from datetime import datetime, timedelta
from pathlib import Path
from shutil import copyfile

import numpy as np

from aoi.data.dataset import LabeledImage, read_image, write_image
from aoi.inspection.decision import Thresholds
from aoi.simulation.board_maker import Tile, make_board
from aoi.simulation.incidents import IMAGE_KINDS, Incident, apply_to_image, shift_of
from app.core.config import Settings
from app.db import boards, models, settings
from app.db.connection import Database
from app.services.inspection import inspect_image, refresh_board, save_result
from app.services.model_registry import ModelRegistry

log = logging.getLogger(__name__)


class NotReadyError(Exception):
    """Thiếu thứ gì đó để chạy trạm, kèm cách khắc phục."""


def labeled_images(config: Settings, part: str) -> list[LabeledImage]:
    if not config.data.exists():
        raise NotReadyError("Chưa có bộ ảnh VisA. Chạy python scripts/download_visa.py trước")
    return config.data.labeled(part)


class Conveyor:
    def __init__(self, config: Settings, database: Database, registry: ModelRegistry):
        self.config = config
        self.database = database
        self.registry = registry
        self.error: str | None = None
        self._images: list[LabeledImage] | None = None
        self._step_lock = threading.Lock()  # hai bảng vào cùng lúc sẽ trùng số seri
        self._running = threading.Event()
        self._closed = threading.Event()
        self._thread: threading.Thread | None = None

    # ---- chạy, dừng ----

    @property
    def running(self) -> bool:
        return self._running.is_set()

    def start(self) -> None:
        self.error = None
        self._running.set()
        if self._thread is None:
            self._thread = threading.Thread(target=self._loop, name="conveyor", daemon=True)
            self._thread.start()

    def pause(self) -> None:
        self._running.clear()

    def close(self) -> None:
        self._running.clear()
        self._closed.set()
        if self._thread:
            self._thread.join(timeout=10)

    def _loop(self) -> None:
        while not self._closed.is_set():
            if not self._running.wait(timeout=0.5):
                continue
            try:
                self.step()
            except Exception as error:
                # Dừng và báo, không chạy tiếp như không có gì.
                log.exception("Băng chuyền dừng vì lỗi")
                self.error = str(error)
                self._running.clear()
            self._closed.wait(self.config.line.seconds_per_board)

    # ---- một bảng ----

    def images(self) -> list[LabeledImage]:
        """Ảnh đóng vai hàng sản xuất."""
        if self._images is None:
            self._images = labeled_images(self.config, "line")
        return self._images

    def step(self, incidents: list[Incident] | None = None) -> int:
        """Đưa một bảng qua trạm, trả về id của bảng. Không truyền incidents thì dùng các sự cố đang bật."""
        with self._step_lock:
            return self._step(incidents)

    def _step(self, incidents: list[Incident] | None) -> int:
        line, plan, images = self.config.line, self.config.board, self.images()
        with self.database.connect() as db:
            last = boards.last_board(db)
            model = models.active(db)
            thresholds: Thresholds = settings.get_thresholds(db, self.config.thresholds)
            if incidents is None:
                enabled = settings.get(db, "incidents", [])
                incidents = [n.incident for n in self.config.incidents if n.incident.id in enabled]
        inspector = self.registry.load(model)

        number = int(last["serial"].rsplit("-", 1)[1]) + 1 if last else 1
        when = (
            datetime.fromisoformat(last["captured_at"]) + timedelta(minutes=line.minutes_per_board)
            if last
            else line.start_at
        )
        serial = f"MB-{when:%y%m%d}-{number:06d}"
        station = line.stations[(number - 1) % len(line.stations)]
        # Cùng seed và cùng số thứ tự thì ra cùng một bảng, nên chạy lại được y hệt.
        rng = np.random.default_rng([line.seed, number])
        active = [i for i in incidents if i.hits_board(station, when)]
        factor = float(np.prod([i.level for i in active if i.kind == "more_defects"]))
        tiles = make_board(images, plan, rng, factor)

        shots = [shot for tile in tiles if (shot := self._shoot(tile, serial, active, rng))]
        results = [
            (shot, inspect_image(inspector, self.config.station_dir / shot["file"], shot["board_type"]))
            for shot in shots
        ]
        with self.database.connect() as db:
            board_id = boards.insert(
                db,
                "boards",
                serial=serial,
                station=station,
                shift=shift_of(when),
                captured_at=when.isoformat(timespec="seconds"),
                rows=plan.rows,
                cols=plan.cols,
                expected_images=plan.tile_count,
            )
            for shot, result in results:
                image_id = boards.insert(db, "board_images", board_id=board_id, **shot)
                save_result(db, image_id, model["id"], thresholds, result)
            refresh_board(db, board_id)
        return board_id

    def _shoot(self, tile: Tile, serial: str, incidents: list[Incident], rng: np.random.Generator) -> dict | None:
        """Giả lập máy chụp: áp sự cố, ghi file. Trả về None nếu ảnh bị rớt."""
        hits = [i for i in incidents if i.hits_cell(tile.row, tile.col, rng)]
        kinds = {i.kind for i in hits}
        if "missing_image" in kinds:
            return None
        file = Path("images") / serial / f"{tile.row}-{tile.col}.jpg"
        path = self.config.station_dir / file
        path.parent.mkdir(parents=True, exist_ok=True)
        damages = [i for i in hits if i.kind in IMAGE_KINDS]
        if damages:
            image = read_image(tile.source.path)
            for incident in damages:
                image = apply_to_image(image, incident, rng)
            write_image(path, image)
        else:
            copyfile(tile.source.path, path)  # chép nguyên file, không nén lại lần nữa
        if "corrupt_image" in kinds:
            path.write_bytes(path.read_bytes()[:16])  # file bị cắt ngang khi đang ghi
        return {
            "row": tile.row,
            "col": tile.col,
            "file": file.as_posix(),
            "board_type": None if "missing_board_type" in kinds else tile.source.board,
            "source_name": tile.source.name,
            "sim_has_defect": int(tile.has_defect),
        }
