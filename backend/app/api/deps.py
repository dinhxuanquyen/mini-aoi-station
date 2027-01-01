"""Những thứ mọi đường dẫn API đều cần."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings
from app.db.connection import Database
from app.services.conveyor import Conveyor
from app.services.model_registry import ModelRegistry


@dataclass(frozen=True)
class Services:
    settings: Settings
    database: Database
    registry: ModelRegistry
    conveyor: Conveyor


def get_services(request: Request) -> Services:
    return request.app.state.services


ServicesDep = Annotated[Services, Depends(get_services)]
