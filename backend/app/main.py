"""Khởi động máy chủ:  uvicorn app.main:create_app --factory --app-dir backend"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import assistant, boards, datasets, labeling, models, station, stats
from app.api.deps import Services
from app.core.config import Settings, load_settings
from app.db.connection import Database
from app.services.assistant import Assistant
from app.services.conveyor import Conveyor, NotReadyError
from app.services.model_registry import ModelError, ModelRegistry

# Trang mới: viết một file trong app/api có biến router, rồi thêm vào danh sách này.
PAGES = (station, boards, stats, models, labeling, datasets, assistant)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    database = Database(settings.db_path)
    registry = ModelRegistry(settings.model_dir, settings.train_report_dir)
    with database.connect() as db:
        registry.sync(db)
    conveyor = Conveyor(settings, database, registry)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        conveyor.close()

    app = FastAPI(title="Mini AOI Factory", lifespan=lifespan)
    app.state.services = Services(settings, database, registry, conveyor, Assistant(settings))
    for page in PAGES:
        app.include_router(page.router)

    @app.exception_handler(ModelError)
    def model_error(_: Request, error: ModelError):
        return JSONResponse({"detail": str(error)}, status_code=409)

    @app.exception_handler(NotReadyError)
    def not_ready(_: Request, error: NotReadyError):
        return JSONResponse({"detail": str(error)}, status_code=503)

    @app.get("/api/health", tags=["health"])
    def health():
        return {"status": "ok"}

    return app
