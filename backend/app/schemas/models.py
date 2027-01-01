"""Dữ liệu gửi lên khi đổi model."""

from pydantic import BaseModel, Field


class ReasonIn(BaseModel):
    """Đổi model thì phải ghi lý do, để sau này truy lại được vì sao."""

    reason: str = Field(min_length=5, max_length=500)
