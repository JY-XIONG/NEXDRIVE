import json
from pathlib import Path

from fastapi.testclient import TestClient
from langchain_core.documents import Document

from app.agent.context import AgentRuntimeContext
from app.agent.middleware import monitored_tool
from app.agent.tools.report_tools import build_report_tools, current_month
from app.core.config import Settings
from app.core.exceptions import ConfigurationError
from app.models import User, Vehicle
from app.rag.document_loader import file_md5, list_knowledge_files, load_document
from app.rag.vector_store import KnowledgeBaseInitializer, create_embeddings
from tests.conftest import register_and_login


class FakeSink:
    def __init__(self) -> None:
        self.documents: list[Document] = []
        self.deleted_ids: list[str] = []

    def add_documents(
        self, documents: list[Document], ids: list[str] | None = None
    ) -> None:
        assert ids and len(ids) == len(documents)
        self.documents.extend(documents)

    def delete(self, ids: list[str]) -> None:
        self.deleted_ids.extend(ids)


def test_document_loading_hash_and_dedup(tmp_path: Path) -> None:
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    path = knowledge / "guide.txt"
    path.write_text("轮胎检查。\n" * 100, encoding="utf-8")
    assert len(file_md5(path)) == 32
    assert len(list_knowledge_files(knowledge)) == 1
    assert load_document(path)[0].page_content.startswith("轮胎")
    sink = FakeSink()
    initializer = KnowledgeBaseInitializer(
        sink,
        knowledge,
        tmp_path / "hashes.json",
        Settings(_env_file=None, rag_chunk_size=100, rag_chunk_overlap=10),
    )
    first = initializer.run()
    second = initializer.run()
    assert first["added_files"] == 1
    assert first["added_chunks"] > 0
    assert second == {"added_files": 0, "added_chunks": 0}
    path.write_text("更新后的轮胎检查。\n" * 100, encoding="utf-8")
    third = initializer.run()
    assert third["added_files"] == 1
    assert sink.deleted_ids


def test_missing_embedding_key_is_clear() -> None:
    try:
        create_embeddings(Settings(_env_file=None, dashscope_api_key=None))
    except ConfigurationError as exc:
        assert "DASHSCOPE_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected ConfigurationError")


def test_runtime_context_and_real_current_month(db) -> None:
    first = AgentRuntimeContext(user_id=1, db=db)
    second = AgentRuntimeContext(user_id=2, db=db)
    first.report = True
    assert second.report is False
    from datetime import datetime
    from zoneinfo import ZoneInfo

    assert current_month() == datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m")


def test_report_tool_switches_only_request_context(db) -> None:
    user = User(username="reporter", email="reporter@example.com", password_hash="unused")
    db.add(user)
    db.commit()
    vehicle = Vehicle(
        user_id=user.id,
        brand="品牌",
        model="车型",
        model_year=2024,
        fuel_type="汽油",
        current_mileage=0,
    )
    db.add(vehicle)
    db.commit()
    first = AgentRuntimeContext(user_id=user.id, vehicle_id=vehicle.id, db=db)
    second = AgentRuntimeContext(user_id=user.id, vehicle_id=vehicle.id, db=db)
    tool = next(
        item
        for item in build_report_tools(first)
        if item.name == "fill_context_for_report"
    )
    result = json.loads(tool.invoke({}))
    assert result["ok"] is True
    assert first.report is True
    assert second.report is False


def test_monitored_tool_does_not_expose_traceback() -> None:
    @monitored_tool("failure")
    def failure() -> str:
        raise RuntimeError("safe error")

    result = json.loads(failure())
    assert result == {"ok": False, "error": "safe error"}
    assert "Traceback" not in json.dumps(result)


def test_sse_format_and_trusted_user(
    client: TestClient, monkeypatch, vehicle_payload: dict
) -> None:
    headers = register_and_login(client)
    vehicle = client.post("/api/vehicles", headers=headers, json=vehicle_payload).json()
    seen: dict = {}

    async def fake_stream(self, message: str):
        seen["user_id"] = self.context.user_id
        seen["vehicle_id"] = self.context.vehicle_id
        yield "tool", {"name": "get_vehicle_profile", "content": "{}"}
        yield "message", {"content": f"收到：{message}"}

    monkeypatch.setattr("app.api.routes.chat.ReactAgent.stream_events", fake_stream)
    response = client.post(
        "/api/chat/stream",
        headers=headers,
        json={"message": "查询车辆", "vehicle_id": vehicle["id"]},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: tool\ndata:" in response.text
    assert "event: message\ndata:" in response.text
    assert "event: done\ndata:" in response.text
    assert seen["user_id"] > 0
    assert seen["vehicle_id"] == vehicle["id"]
    injected = client.post(
        "/api/chat/stream",
        headers=headers,
        json={"message": "test", "user_id": 999},
    )
    assert injected.status_code == 422


def test_sse_tool_exception_is_safe(
    client: TestClient, monkeypatch
) -> None:
    headers = register_and_login(client)

    async def broken_stream(self, message: str):
        if False:
            yield "message", {}
        raise RuntimeError("internal detail")

    monkeypatch.setattr("app.api.routes.chat.ReactAgent.stream_events", broken_stream)
    response = client.post(
        "/api/chat/stream",
        headers=headers,
        json={"message": "test"},
    )
    assert "event: error" in response.text
    assert "Traceback" not in response.text
