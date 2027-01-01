"""Trang Dữ liệu: các tập ảnh, kiểm tra chất lượng và tải nhãn COCO."""

from collections import Counter
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from aoi.data import yolo_format
from aoi.data.coco import to_coco
from aoi.data.dataset import Sample, load_labels
from aoi.data.quality import QualityLimits, check_images, find_overlap, images_in
from aoi.data.split import board_group, load_part
from app.api.deps import ServicesDep
from app.core.config import Settings
from app.services.conveyor import NotReadyError

router = APIRouter(prefix="/api/datasets", tags=["datasets"])
PARTS = ("train", "val", "test")
Part = Literal["train", "val", "test"]


def read_part(settings: Settings, part: str) -> list[Sample]:
    if not (settings.data_root / "PCBData").exists():
        raise NotReadyError("Chưa có dữ liệu DeepPCB. Chạy python scripts/download_data.py trước")
    return load_part(settings.data_root, part)


def lots(settings: Settings) -> list[str]:
    folder = settings.incoming_dir
    return sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []


def source_images(settings: Settings, source: str) -> list[tuple[str, Path]]:
    """source là train, val, test hoặc tên một lô. Tên lô phải có trong danh sách nên không đọc ra ngoài được."""
    if source in PARTS:
        return [(s.name, s.test_path) for s in read_part(settings, source)]
    if source in lots(settings):
        return images_in(settings.incoming_dir / source)
    raise HTTPException(404, "Không có tập ảnh này")


def yolo_ready() -> bool:
    try:
        yolo_format.label_line_to_yolo("0 0 640 640 1", 640, 640)
    except NotImplementedError:
        return False
    except Exception:  # đã viết nhưng còn lỗi: pytest tests/exercises sẽ chỉ ra
        return False
    return True


@router.get("")
def overview(services: ServicesDep):
    parts = []
    for part in PARTS:
        samples = read_part(services.settings, part)
        classes = Counter(b.class_id for s in samples for b in load_labels(s.label_path))
        parts.append(
            {
                "name": part,
                "images": len(samples),
                "boxes": sum(classes.values()),
                "classes": dict(sorted(classes.items())),
                "groups": sorted({board_group(s) for s in samples}),
            }
        )
    return {"parts": parts, "lots": lots(services.settings), "yolo_ready": yolo_ready()}


@lru_cache(maxsize=16)
def cached_check(images: tuple, held_out: tuple, _stamp: float) -> dict:
    limits = QualityLimits()
    report = check_images(images, limits)
    overlap = [{**asdict(p), "with": name} for name, others in held_out for p in find_overlap(images, others, limits)]
    return {
        "limits": asdict(limits),
        "count": len(images),
        "flagged": [asdict(i) for i in report.flagged],
        "pairs": [asdict(p) for p in report.pairs],
        "overlap": overlap,
    }


@router.get("/{source}/quality")
def quality(source: str, services: ServicesDep):
    """Mất khoảng 10 giây với 800 ảnh. Kết quả được nhớ đến khi danh sách ảnh hoặc giờ sửa file thay đổi."""
    images = tuple(source_images(services.settings, source))
    held_out = tuple((p, tuple(source_images(services.settings, p))) for p in ("val", "test") if p != source)
    return cached_check(images, held_out, max((path.stat().st_mtime for _, path in images), default=0.0))


@router.get("/{source}/images/{name:path}")
def picture(source: str, name: str, services: ServicesDep):
    path = dict(source_images(services.settings, source)).get(name)
    if path is None:
        raise HTTPException(404, "Không có ảnh này")
    return FileResponse(path)


@router.get("/{part}/coco")
def coco(part: Part, services: ServicesDep):
    data = to_coco(read_part(services.settings, part), services.settings.data_root, f"Mini AOI Factory, {part}")
    return JSONResponse(data, headers={"Content-Disposition": f'attachment; filename="instances_{part}.json"'})
