"""Runs against a real PostgreSQL with pgvector, and the offline stand-in for the AI."""
import os
from concurrent.futures import ThreadPoolExecutor

os.environ["AI"] = "offline"
os.environ["MAX_DISTANCE"] = "0.85"

import pytest
from fastapi.testclient import TestClient

from app import main, store

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    store.ingest("docs", main.model)
    with store.connect() as db:
        db.execute("DELETE FROM usage")
    main.recent.clear()


def ask(question, visitor="1.1.1.1"):
    return client.post("/ask", json={"question": question}, headers={"X-Forwarded-For": visitor})


@pytest.mark.parametrize("question, source, fact", [
    ("How fast is the database failover?", "Projects: High-availability PostgreSQL", "5.1 seconds"),
    ("Which university did he study at?", "About Pradeep: Education", "Annamalai"),
    ("How much did the load balancers save?", "Work results: Cloud costs", "22,500"),
    ("What happens to a bad release?", "Projects: Autoscaling app", "rolled back"),
])
def test_finds_the_right_passage(question, source, fact):
    reply = ask(question).json()
    assert reply["sources"][0] == source
    assert fact in reply["answer"]
    assert reply["notes"][0]["title"] == source and fact in reply["notes"][0]["text"]


def test_unrelated_question_never_reaches_the_model(monkeypatch):
    monkeypatch.setattr(main.model, "answer", lambda *a: pytest.fail("the model was called"))
    assert ask("banana pancake recipe please").json() == {"answer": main.UNKNOWN, "sources": [], "notes": []}


def test_daily_limit_holds_under_parallel_questions():
    with ThreadPoolExecutor(10) as pool:
        assert sum(pool.map(lambda _: store.take_question(15), range(40))) == 15


def test_daily_limit_message(monkeypatch):
    monkeypatch.setattr(main, "DAILY_LIMIT", 1)
    assert ask("Where did he study?").status_code == 200
    assert ask("Where did he study?").status_code == 429


def test_visitor_limit_cannot_be_dodged_with_a_fake_address():
    codes = [ask("Where did he study?", f"9.9.9.{i}, 1.1.1.1").status_code for i in range(main.PER_MINUTE + 1)]
    assert codes == [200] * main.PER_MINUTE + [429]
    assert ask("Where did he study?", "2.2.2.2").status_code == 200


def test_countries_the_free_tier_excludes_are_refused():
    def code(country):
        return client.post("/ask", json={"question": "Where did he study?"},
                           headers={"X-Vercel-IP-Country": country}).status_code
    assert [code(c) for c in ("DE", "GB", "CH", "IN", "US")] == [451, 451, 451, 200, 200]


def test_long_or_empty_questions_are_refused():
    assert ask("x" * 301).status_code == 422
    assert ask("").status_code == 422


def test_errors_do_not_leak_details(monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("password=hunter2")
    monkeypatch.setattr(main.model, "embed", broken)
    reply = ask("Where did he study?")
    assert reply.status_code == 503 and "hunter2" not in reply.text


def test_loading_twice_does_not_duplicate():
    assert store.ingest("docs", main.model) == store.ingest("docs", main.model)
    with store.connect() as db:
        assert db.execute("SELECT count(*) = count(DISTINCT title) FROM passages").fetchone()[0]
