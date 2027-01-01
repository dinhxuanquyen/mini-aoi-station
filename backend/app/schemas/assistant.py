"""Kiểu dữ liệu vào của trợ lý."""

from typing import Annotated

from pydantic import BaseModel, StringConstraints


class QuestionIn(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=500)]
