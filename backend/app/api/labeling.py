"""API của trang gán nhãn. Logic nằm trong aoi.data.labeling, file này chỉ nối với web."""

import json
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from aoi.data.dataset import Box, Sample, read_gray
from aoi.data.defect_names import DEFECT_NAMES
from aoi.data.labeling import LabelDoc, LabelStore, practice_samples
from app.schemas.labeling import DefectClass, ImageSummary, Labels, SaveLabels

ROOT = Path(__file__).resolve().parents[3]
CATALOG = ROOT / "configs" / "defect_catalog.json"
EXAMPLES = ROOT / "docs" / "defects"

router = APIRouter(prefix="/api/labeling", tags=["labeling"])


@lru_cache
def default_store() -> LabelStore:
    return LabelStore(practice_samples(ROOT / "data" / "DeepPCB"), ROOT / "data" / "labeling")


def get_store() -> LabelStore:
    try:
        return default_store()
    except FileNotFoundError as error:
        raise HTTPException(503, "Chưa có dữ liệu. Chạy python scripts/download_data.py trước.") from error


Store = Annotated[LabelStore, Depends(get_store)]


def find(store: LabelStore, name: str) -> Sample:
    try:
        return store.sample(name)
    except KeyError as error:
        raise HTTPException(404, f"Không có ảnh {name} trong danh sách gán nhãn") from error


def to_response(sample: Sample, doc: LabelDoc) -> Labels:
    height, width = read_gray(sample.test_path).shape
    return Labels(
        name=sample.name,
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
    return FileResponse(EXAMPLES / f"{DEFECT_NAMES[class_id].en}.png")


@router.get("/images")
def list_images(store: Store) -> list[ImageSummary]:
    docs = ((name, store.load(name)) for name in store.samples)
    return [ImageSummary(name=name, status=d.status, box_count=len(d.boxes)) for name, d in docs]


@router.get("/images/{name}")
def get_labels(name: str, store: Store) -> Labels:
    return to_response(find(store, name), store.load(name))


@router.put("/images/{name}")
def save_labels(name: str, body: SaveLabels, store: Store) -> Labels:
    sample = find(store, name)
    try:
        doc = store.save(name, [Box(**b.model_dump()) for b in body.boxes], body.approved)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return to_response(sample, doc)


@router.get("/images/{name}/{kind}.jpg")
def get_image(name: str, kind: Literal["test", "template"], store: Store) -> FileResponse:
    sample = find(store, name)
    return FileResponse(sample.test_path if kind == "test" else sample.template_path)
