"""Kiểu dữ liệu vào và ra của trang gán nhãn."""

from typing import Literal

from pydantic import BaseModel


class LabelBox(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int
    class_id: int


class SaveLabels(BaseModel):
    boxes: list[LabelBox]
    approved: bool = False


class ImageSummary(BaseModel):
    name: str
    status: Literal["new", "draft", "approved"]
    box_count: int


class Labels(BaseModel):
    name: str
    width: int
    height: int
    status: Literal["new", "draft", "approved"]
    boxes: list[LabelBox]
    updated_at: str | None


class DefectClass(BaseModel):
    id: int
    en: str
    vi: str
    zh: str
    pinyin: str
    signs: str  # Quyền viết trong configs/defect_catalog.json, rỗng là chưa viết
    confused_with: str
