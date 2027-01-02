"""Trang Dữ liệu: các tập ảnh, kiểm tra chất lượng và tải nhãn COCO."""

from collections import Counter
from dataclasses import asdict
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from aoi.data.coco import to_coco
from aoi.data.dataset import LabeledImage
from aoi.data.quality import ImageFile, QualityLimits, check_images, find_overlap, images_in
from app.api.deps import ServicesDep
from app.core.config import Settings
from app.services.conveyor import labeled_images

router = APIRouter(prefix="/api/datasets", tags=["datasets"])
PARTS = ("train", "val", "test")
Part = Literal["train", "val", "test"]


@lru_cache(maxsize=4)
def read_part(settings: Settings, part: str) -> list[LabeledImage]:
    return labeled_images(settings, part)


def lots(settings: Settings) -> list[str]:
    folder = settings.incoming_dir
    return sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []


def source_images(settings: Settings, source: str) -> list[ImageFile]:
    """source là train, val, test hoặc tên một lô. Tên lô phải có trong danh sách nên không đọc ra ngoài được."""
    if source in PARTS:
        return [ImageFile(i.name, i.path, i.board) for i in read_part(settings, source)]
    if source in lots(settings):
        return images_in(settings.incoming_dir / source)
    raise HTTPException(404, "Không có tập ảnh này")


@router.get("")
def overview(services: ServicesDep):
    parts = []
    for part in PARTS:
        images = read_part(services.settings, part)
        classes = Counter(b.class_id for i in images for b in i.boxes)
        parts.append(
            {
                "name": part,
                "images": len(images),
                "good": sum(i.is_good for i in images),
                "boxes": sum(classes.values()),
                "classes": dict(sorted(classes.items())),
                "boards": dict(sorted(Counter(i.board for i in images).items())),
            }
        )
    return {"parts": parts, "lots": lots(services.settings)}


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
    """Mất khoảng nửa phút với tập train. Kết quả được nhớ đến khi danh sách ảnh hoặc giờ sửa file thay đổi."""
    images = tuple(source_images(services.settings, source))
    held_out = tuple((p, tuple(source_images(services.settings, p))) for p in ("val", "test") if p != source)
    return cached_check(images, held_out, max((path.stat().st_mtime for _, path, _ in images), default=0.0))


@router.get("/{source}/images/{name:path}")
def picture(source: str, name: str, services: ServicesDep):
    path = next((i.path for i in source_images(services.settings, source) if i.name == name), None)
    if path is None:
        raise HTTPException(404, "Không có ảnh này")
    return FileResponse(path)


@router.get("/{part}/coco")
def coco(part: Part, services: ServicesDep):
    data = to_coco(read_part(services.settings, part), services.settings.data_root, f"VisA pcb1-4, {part}")
    return JSONResponse(data, headers={"Content-Disposition": f'attachment; filename="instances_{part}.json"'})
