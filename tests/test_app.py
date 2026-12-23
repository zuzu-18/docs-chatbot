"""Runs against a real PostgreSQL with pgvector, and the offline stand-in for the AI."""
import os
from concurrent.futures import ThreadPoolExecutor

os.environ["AI"] = "offline"
os.environ["MAX_DISTANCE"] = "0.85"

import pytest
from fastapi.testclient import TestClient

from app import ai, main, store, talk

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
    assert ask("banana pancake recipe please").json()["answer"] == talk.CANNOT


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
    assert ask("   ").status_code == 422


@pytest.mark.parametrize("text, part", [
    ("hi", "Pradeep's chatbot"), ("Hii!", "Pradeep's chatbot"), ("hi e", "Pradeep's chatbot"), ("how are you?", "doing well"),
    ("who are you", "not Pradeep himself"), ("ok thanks", "welcome"), ("bye", "Bye!"), ("What can you do?", "Kubernetes")])
def test_small_talk_is_answered_without_the_database_or_the_model(monkeypatch, text, part):
    monkeypatch.setattr(store, "connect", lambda: pytest.fail("the database was used"))
    reply = ask(text).json()
    assert part in reply["answer"] and len(reply["next"]) == 3


@pytest.mark.parametrize("text", ["hi, where did he study?", "good projects he built", "what is his role", "help desk experience"])
def test_real_questions_are_not_taken_for_small_talk(text):
    assert talk.small_talk(text) is None


def test_every_note_has_a_suggestion_and_no_suggestion_is_stale():
    with store.connect() as db:
        assert {t for t, in db.execute("SELECT title FROM passages")} == set(talk.SUGGEST)


def test_suggestions_skip_what_was_asked():
    asked = [talk.SUGGEST[t] for t in talk.START[:3]]
    assert not set(talk.suggest(talk.START, asked)) & set(asked)


def test_an_answer_missing_from_the_notes_is_said_politely(monkeypatch):
    monkeypatch.setattr(main.model, "answer", lambda *a: ai.NOT_FOUND)
    reply = ask("How fast is the database failover?").json()
    assert reply["answer"] == talk.NOT_IN_NOTES and reply["notes"] == [] and len(reply["next"]) == 3


def test_a_follow_up_finds_the_notes_of_the_question_before():
    history = [{"question": "Which Computer Science Engineering degree did he take at Annamalai University?",
                "answer": "A B.E."}]
    reply = client.post("/ask", json={"question": "tell me more", "history": history}).json()
    assert "About Pradeep: Education" in reply["sources"]
    assert client.post("/ask", json={"question": "more", "history": history * 4}).status_code == 422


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
