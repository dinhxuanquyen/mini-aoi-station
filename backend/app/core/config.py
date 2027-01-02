"""Đọc cấu hình từ biến môi trường và configs/station.yaml."""

import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv

from aoi.assistant.answer import AssistantConfig
from aoi.data.visa import VisaDataset
from aoi.inspection.decision import Thresholds
from aoi.monitoring.alerts import AlertConfig
from aoi.simulation.board_maker import BoardPlan
from aoi.simulation.incidents import Incident

ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class NamedIncident:
    incident: Incident
    name: str
    name_zh: str


@dataclass(frozen=True)
class LineConfig:
    stations: tuple[str, ...]
    start_at: datetime
    minutes_per_board: float
    seconds_per_board: float
    seed: int


@dataclass(frozen=True)
class LlmConfig:
    """Lấy từ .env. Provider ollama chạy nội bộ nên không cần api_key."""

    provider: str
    api_key: str = field(repr=False)  # không để lộ khóa khi in cấu hình ra log
    model: str | None
    base_url: str | None = None


@dataclass(frozen=True)
class Settings:
    data_root: Path  # thư mục VisA
    split_file: Path
    boards_file: Path  # ảnh gốc và vùng cần soi của từng loại mạch
    station_dir: Path  # cơ sở dữ liệu và ảnh của trạm
    incoming_dir: Path  # mỗi lô ảnh mới nhận là một thư mục con
    model_dir: Path
    train_report_dir: Path  # nơi scripts/train_yolo.py ghi lại cấu hình của từng lần train
    board: BoardPlan
    line: LineConfig
    thresholds: Thresholds
    alert: AlertConfig
    incidents: tuple[NamedIncident, ...]
    handbook_dir: Path = ROOT / "docs" / "handbook"
    assistant: AssistantConfig = AssistantConfig()
    llm: LlmConfig | None = None
    ticket: str | None = None  # tên phiếu việc nếu đang mở dữ liệu của một phiếu

    @property
    def data(self) -> VisaDataset:
        return VisaDataset(self.data_root, self.split_file)

    @property
    def golden_dir(self) -> Path:
        return self.model_dir / "golden"

    @property
    def labeling_dir(self) -> Path:
        return self.station_dir.parent / "labeling"

    @property
    def db_path(self) -> Path:
        return self.station_dir / "station.db"


def parse_incident(raw: dict) -> NamedIncident:
    raw = dict(raw)
    name, name_zh = raw.pop("name", raw["id"]), raw.pop("name_zh", "")
    for key in ("stations", "shifts"):
        raw[key] = tuple(raw.get(key, ()))
    raw["cells"] = tuple(tuple(cell) for cell in raw.get("cells", ()))
    for key in ("start", "end"):
        if raw.get(key):
            raw[key] = datetime.fromisoformat(raw[key])
    return NamedIncident(Incident(**raw), name, name_zh)


def env_path(name: str, default: Path) -> Path:
    return Path(os.environ.get(name) or default)


def load_llm() -> LlmConfig | None:
    load_dotenv(ROOT / ".env")  # biến môi trường đã đặt sẵn thì được ưu tiên hơn .env
    provider, key, model, base_url = (
        os.environ.get(name, "").strip() for name in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL", "LLM_BASE_URL")
    )
    if not provider and not key:
        return None
    return LlmConfig(provider or "anthropic", key, model or None, base_url or None)


def load_settings() -> Settings:
    config_path = env_path("AOI_CONFIG", ROOT / "configs" / "station.yaml")
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    line = raw["line"]
    station_dir = env_path("AOI_STATION_DIR", ROOT / "data" / "assembly" / "station")
    ticket_file = station_dir / "ticket.txt"
    return Settings(
        data_root=env_path("AOI_DATA_ROOT", ROOT / "data" / "VisA"),
        split_file=ROOT / "configs" / "visa_split.csv",
        boards_file=ROOT / "configs" / "assembly_boards.json",
        station_dir=station_dir,
        incoming_dir=env_path("AOI_INCOMING_DIR", ROOT / "data" / "assembly" / "incoming"),
        model_dir=env_path("AOI_MODEL_DIR", ROOT / "models"),
        train_report_dir=ROOT / "reports" / "b2",
        board=BoardPlan(**raw["board"]),
        line=LineConfig(
            stations=tuple(line["stations"]),
            start_at=datetime.fromisoformat(line["start_at"]),
            minutes_per_board=line["minutes_per_board"],
            seconds_per_board=line["seconds_per_board"],
            seed=line["seed"],
        ),
        thresholds=Thresholds(**raw["thresholds"]),
        alert=AlertConfig(**raw["alert"]),
        incidents=tuple(parse_incident(i) for i in raw.get("incidents", [])),
        llm=load_llm(),
        ticket=ticket_file.read_text(encoding="utf-8").strip() if ticket_file.exists() else None,
    )
