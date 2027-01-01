"""Hỏi đáp dựa trên sổ tay trong docs/handbook/."""

from dataclasses import asdict

from fastapi import APIRouter

from app.api.deps import ServicesDep
from app.schemas.assistant import QuestionIn

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.get("")
def status(services: ServicesDep):
    assistant = services.assistant
    return {
        "llm": assistant.llm is not None,
        "llm_model": getattr(assistant.llm, "model", None),
        "llm_server": getattr(assistant.llm, "server", None),  # None là dịch vụ bên ngoài
        "llm_problem": assistant.llm_problem,
        "passages": [{"id": p.id, "title": p.title, "heading": p.heading} for p in assistant.passages()],
    }


@router.post("/ask")
def ask(body: QuestionIn, services: ServicesDep):
    found = services.assistant.ask(body.question)
    return {
        "status": found.status,
        "statements": [asdict(s) for s in found.statements],
        "sources": [{**asdict(p), "label": p.label} for p in found.sources],
        "note": found.note,
    }
