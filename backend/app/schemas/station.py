"""Dữ liệu gửi lên cho màn hình trạm và màn hình QC."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ThresholdsIn(BaseModel):
    review_from: float = Field(ge=0, le=1)
    fail_from: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def in_order(self):
        if self.review_from > self.fail_from:
            raise ValueError("Ngưỡng cần kiểm tra không được lớn hơn ngưỡng lỗi")
        return self


class IncidentsIn(BaseModel):
    enabled: list[str]


class BoxIn(BaseModel):
    x1: int = Field(ge=0)
    y1: int = Field(ge=0)
    x2: int
    y2: int

    @model_validator(mode="after")
    def not_empty(self):
        if self.x2 - self.x1 < 3 or self.y2 - self.y1 < 3:
            raise ValueError("Khung quá nhỏ hoặc bị ngược")
        return self


class ReviewIn(BaseModel):
    action: Literal["confirmed", "false_alarm", "missed", "image_done"]
    detection_id: int | None = None
    box: BoxIn | None = None
    class_id: int = Field(default=0, ge=0, le=6)  # 0: chưa chọn loại
    note: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def has_what_it_needs(self):
        if (self.action in ("confirmed", "false_alarm")) != (self.detection_id is not None):
            raise ValueError("Đúng lỗi và Báo nhầm phải chỉ rõ khung, các việc khác thì không")
        if self.action == "missed" and self.box is None:
            raise ValueError("Bỏ sót phải có khung vẽ thêm")
        return self
