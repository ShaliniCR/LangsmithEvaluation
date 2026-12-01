"""API + memory tests. Memory must survive a page reload (new request with the same
thread_id) and a server restart (new process, same SQLite file)."""

from fastapi.testclient import TestClient

from conftest import MemoryEchoModel
from restaurant_agent.agent import build_agent
from restaurant_agent.api import create_app
from restaurant_agent.service import ChatService, sqlite_checkpointer


def make_client(db):
    def factory():
        cp = sqlite_checkpointer(db)
        return ChatService(agent=build_agent(model=MemoryEchoModel(), checkpointer=cp), checkpointer=cp)

    return TestClient(create_app(factory))


def test_health_works_without_keys(tmp_path):
    r = make_client(tmp_path / "m.sqlite").get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_ready_reports_missing_keys_as_503(tmp_path):
    r = make_client(tmp_path / "m.sqlite").get("/ready")
    assert r.status_code == 503 and "ANTHROPIC_API_KEY" in r.json()["detail"]["missing"]


def test_chat_validates_input(tmp_path):
    assert make_client(tmp_path / "m.sqlite").post("/chat", json={"message": ""}).status_code == 422


def test_memory_survives_page_reload_and_server_restart(tmp_path):
    db = tmp_path / "m.sqlite"
    c1 = make_client(db)
    first = c1.post("/chat", json={"message": "I like Indian food", "user_id": "u1"}).json()
    tid = first["thread_id"]
    assert first["answer"] == "turns=1 first=I like Indian food"
    # page reload: the browser asks for history with its stored thread_id
    hist = c1.get(f"/history/{tid}").json()["messages"]
    assert [m["role"] for m in hist] == ["user", "assistant"]
    # server restart: brand-new app and service, same database file
    c2 = make_client(db)
    again = c2.post("/chat", json={"message": "and something cheap", "user_id": "u1", "thread_id": tid}).json()
    assert again["answer"] == "turns=2 first=I like Indian food"
    assert len(c2.get(f"/history/{tid}").json()["messages"]) == 4


def test_threads_are_isolated(tmp_path):
    c = make_client(tmp_path / "m.sqlite")
    a = c.post("/chat", json={"message": "A"}).json()
    b = c.post("/chat", json={"message": "B"}).json()
    assert a["thread_id"] != b["thread_id"] and b["answer"] == "turns=1 first=B"


def test_index_page_keeps_thread_id_in_local_storage(tmp_path):
    html = make_client(tmp_path / "m.sqlite").get("/").text
    assert "localStorage" in html and "/history/" in html
