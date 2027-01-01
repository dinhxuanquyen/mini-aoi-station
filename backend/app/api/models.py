"""Vòng cải tiến: ảnh máy làm sai, so model cũ với mới, đổi model và quay về bản cũ."""

from fastapi import APIRouter, HTTPException

from aoi.data.split import board_group, load_train_val
from aoi.evaluation.model_check import check_model
from app.api.deps import Services, ServicesDep
from app.db import models, retrain, settings
from app.schemas.models import ReasonIn
from app.services.conveyor import NotReadyError

router = APIRouter(prefix="/api", tags=["models"])


def comparison_samples(services: Services) -> list:
    """Ảnh val không thuộc hàng sản xuất, vì ảnh hàng sản xuất có thể đã vào tập train của model mới."""
    config = services.settings
    if not (config.data_root / "PCBData").exists():
        raise NotReadyError("Chưa có dữ liệu DeepPCB. Chạy python scripts/download_data.py trước")
    _, val = load_train_val(config.data_root)
    return [s for s in val if board_group(s) not in config.line.production_groups]


def find_model(db, model_id: int):
    model = models.get(db, model_id)
    if model is None:
        raise HTTPException(404, "Không có model này")
    return model


@router.get("/models")
def list_models(services: ServicesDep):
    with services.database.connect() as db:
        services.registry.sync(db)  # model vừa train xong thì hiện ra luôn
        previous = models.previous(db)
        return {
            "active_id": models.active(db)["id"],
            "previous": dict(previous) if previous else None,
            "versions": [
                {**dict(m), "evaluation": models.latest_evaluation(db, m["id"])} for m in models.all_versions(db)
            ],
            "history": [dict(h) for h in models.history(db)],
        }


@router.post("/models/{model_id}/evaluate")
def evaluate(model_id: int, services: ServicesDep):
    """Chấm model trên bộ ảnh so sánh, với ngưỡng đang đặt ở trạm. Có thể mất vài phút khi chạy YOLO bằng CPU."""
    with services.database.connect() as db:
        model = find_model(db, model_id)
        threshold = settings.get_thresholds(db, services.settings.thresholds).review_from
    samples = comparison_samples(services)
    result = check_model(services.registry.load(model), samples, threshold)
    dataset = f"val: {', '.join(sorted({board_group(s) for s in samples}))}"
    with services.database.connect() as db:
        models.add_evaluation(db, model_id, dataset, result)
        return models.latest_evaluation(db, model_id)


@router.post("/models/{model_id}/activate", status_code=204)
def activate(model_id: int, body: ReasonIn, services: ServicesDep):
    """Chỉ áp dụng cho bảng vào sau. Kết quả cũ vẫn ghi tên model cũ."""
    with services.database.connect() as db:
        model = find_model(db, model_id)
        if models.active(db)["id"] == model_id:
            raise HTTPException(409, "Model này đang được dùng rồi")
        if models.latest_evaluation(db, model_id) is None:
            raise HTTPException(409, "Phải đo model này trước khi đưa vào dùng")
        services.registry.load(model)  # hỏng thì báo ngay bây giờ, không đợi đến lúc bảng vào trạm
        models.activate(db, model_id, body.reason.strip())


@router.post("/models/rollback", status_code=204)
def rollback(body: ReasonIn, services: ServicesDep):
    """Quay về model dùng ngay trước đó. Không đòi đo lại, vì đây là lối thoát khi có sự cố."""
    with services.database.connect() as db:
        previous = models.previous(db)
        if previous is None:
            raise HTTPException(409, "Chưa từng dùng model nào khác")
        services.registry.load(previous)
        models.activate(db, previous["id"], f"Quay về bản cũ: {body.reason.strip()}")


@router.get("/retrain/images")
def wrong_images(services: ServicesDep):
    """Ảnh máy báo nhầm, bỏ sót hoặc nói sai loại, theo lời QC."""
    hidden = {"file"}
    with services.database.connect() as db:
        return [{k: v for k, v in r.items() if k not in hidden} for r in retrain.wrong_images(db)]
