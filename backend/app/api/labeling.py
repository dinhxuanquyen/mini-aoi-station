"""API của trang gán nhãn. Logic nằm trong aoi.data.labeling, file này chỉ nối với web."""

import json
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response

from aoi.data.dataset import Box, LabeledImage, image_size, read_image
from aoi.data.defect_names import DEFECT_NAMES
from aoi.data.labeling import LabelDoc, LabelStore, practice_images
from aoi.data.visa import VisaDataset
from app.api.deps import ServicesDep
from app.core.config import ROOT
from app.schemas.labeling import DefectClass, ImageSummary, Labels, SaveLabels
from app.services.conveyor import NotReadyError

CATALOG = ROOT / "configs" / "defect_catalog.json"
EXAMPLES = ROOT / "docs" / "defects"

router = APIRouter(prefix="/api/labeling", tags=["labeling"])


@lru_cache(maxsize=4)
def open_store(data: VisaDataset, folder: Path) -> LabelStore:
    return LabelStore(practice_images(data), folder)


def get_store(services: ServicesDep) -> LabelStore:
    settings = services.settings
    if not settings.data.exists():
        raise NotReadyError("Chưa có bộ ảnh VisA. Chạy python scripts/download_visa.py trước")
    return open_store(settings.data, settings.labeling_dir)


Store = Annotated[LabelStore, Depends(get_store)]


def find(store: LabelStore, name: str) -> LabeledImage:
    try:
        return store.image(name)
    except KeyError as error:
        raise HTTPException(404, f"Không có ảnh {name} trong danh sách gán nhãn") from error


def to_response(image: LabeledImage, doc: LabelDoc) -> Labels:
    width, height = image_size(image.path)
    return Labels(
        name=image.name,
        width=width,
        height=height,
        status=doc.status,
        boxes=[asdict(b) for b in doc.boxes],
        updated_at=doc.updated_at,
    )


@router.get("/classes")
def list_classes() -> list[DefectClass]:
    notes = json.loads(CATALOG.read_text(encoding="utf-8"))
    return [DefectClass(id=i, **asdict(name), **notes[str(i)]) for i, name in DEFECT_NAMES.items()]


@router.get("/classes/{class_id}/example")
def class_example(class_id: int) -> FileResponse:
    if class_id not in DEFECT_NAMES:
        raise HTTPException(404, "Không có loại lỗi này")
    return FileResponse(EXAMPLES / f"{DEFECT_NAMES[class_id].en}.jpg")


@router.get("/images")
def list_images(store: Store) -> list[ImageSummary]:
    docs = ((name, store.load(name)) for name in store.images)
    return [ImageSummary(name=name, status=d.status, box_count=len(d.boxes)) for name, d in docs]


@router.get("/images/{name}")
def get_labels(name: str, store: Store) -> Labels:
    return to_response(find(store, name), store.load(name))


@router.put("/images/{name}")
def save_labels(name: str, body: SaveLabels, store: Store) -> Labels:
    image = find(store, name)
    try:
        doc = store.save(name, [Box(**b.model_dump()) for b in body.boxes], body.approved)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return to_response(image, doc)


@router.get("/images/{name}/photo.jpg")
def get_photo(name: str, store: Store) -> FileResponse:
    return FileResponse(find(store, name).path)


@router.get("/images/{name}/reference.jpg")
def get_reference(name: str, store: Store, services: ServicesDep) -> Response:
    """Ảnh mạch tốt cùng loại, đã xoay cho trùng với ảnh đang gán."""
    image = find(store, name)
    return Response(services.references.beside(image.board, read_image(image.path)), media_type="image/jpeg")
