from dataclasses import replace

import pytest
import yaml
from fastapi.testclient import TestClient

from aoi.assistant.answer import Draft, Statement
from aoi.assistant.evaluation import read_questions
from aoi.assistant.handbook import load_handbook
from app.core.config import ROOT, LlmConfig, load_llm
from app.main import create_app


def test_works_without_api_key(client):
    status = client.get("/api/assistant").json()
    assert status["llm"] is False and len(status["passages"]) > 20
    body = client.post("/api/assistant/ask", json={"question": "Khi nào phải quay về model cũ?"}).json()
    assert body["status"] == "extract"
    assert body["sources"][0]["id"] == "SOP-10#3" and body["sources"][0]["text"]


def test_says_unknown_when_handbook_has_nothing(client):
    body = client.post("/api/assistant/ask", json={"question": "Thời tiết hôm nay thế nào?"}).json()
    assert (body["status"], body["sources"], body["statements"]) == ("unknown", [], [])


@pytest.mark.parametrize("question", ["", "   ", "a" * 501])
def test_empty_or_very_long_question_is_rejected(client, question):
    assert client.post("/api/assistant/ask", json={"question": question}).status_code == 422


def test_llm_answer_carries_its_sources(client, services):
    statement = Statement("Lưu 24 tháng.", "SOP-09#4", "được lưu 24 tháng")

    class FakeLlm:
        def draft(self, question, passages):
            return Draft((statement,))

    services.assistant.llm = FakeLlm()
    body = client.post("/api/assistant/ask", json={"question": "Ảnh kiểm tra lưu trong bao lâu?"}).json()
    assert body["status"] == "answered"
    assert body["statements"] == [vars(statement)]
    assert [s["id"] for s in body["sources"]] == ["SOP-09#4"]


def test_bad_handbook_does_not_stop_the_station(station_settings, tmp_path):
    (tmp_path / "SOP-01-sai.md").write_text("quên dòng tên", encoding="utf-8")
    with TestClient(create_app(replace(station_settings, handbook_dir=tmp_path))) as client:
        assert client.get("/api/station").status_code == 200
        response = client.post("/api/assistant/ask", json={"question": "thiếu linh kiện"})
        assert response.status_code == 503 and "SOP-01-sai.md" in response.json()["detail"]


def test_wrong_provider_is_explained_and_key_stays_hidden(station_settings):
    llm = LlmConfig("khong-co", "khoa-bi-mat", None)
    assert "khoa-bi-mat" not in repr(llm)
    with TestClient(create_app(replace(station_settings, llm=llm))) as client:
        response = client.get("/api/assistant")
        assert "khong-co" in response.json()["llm_problem"] and "khoa-bi-mat" not in response.text


def test_question_files_point_to_real_sections():
    known = {p.id for p in load_handbook(ROOT / "docs" / "handbook")}
    for name in ("assistant_questions.yaml", "assistant_questions_mine.yaml"):
        groups = yaml.safe_load((ROOT / "configs" / name).read_text(encoding="utf-8"))
        for rows in groups.values():
            read_questions(rows, known)


def test_every_handbook_file_says_it_is_made_up():
    for path in (ROOT / "docs" / "handbook").glob("SOP-*.md"):
        assert "Tài liệu giả lập" in path.read_text(encoding="utf-8")


def test_local_llm_needs_no_key_and_says_where_questions_go(station_settings, monkeypatch):
    monkeypatch.setattr("app.core.config.load_dotenv", lambda path: None)
    for name in ("LLM_API_KEY", "LLM_MODEL", "LLM_PROVIDER"):
        monkeypatch.delenv(name, raising=False)
    assert load_llm() is None
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("LLM_BASE_URL", "http://may-chu-ai:11434")
    with TestClient(create_app(replace(station_settings, llm=load_llm()))) as client:
        body = client.get("/api/assistant").json()
        assert body["llm"] is True and body["llm_server"] == "may-chu-ai"
