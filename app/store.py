"""Passages and the daily question count, both in PostgreSQL with pgvector."""
import os
import re
from pathlib import Path

import psycopg

from .ai import DIMENSIONS

SCHEMA = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS passages (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  title text NOT NULL, body text NOT NULL, embedding vector({DIMENSIONS}) NOT NULL);
CREATE TABLE IF NOT EXISTS usage (day date PRIMARY KEY, questions int NOT NULL);
"""


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=15)


def split(text):
    """Split a Markdown page into (title, body), one passage per heading."""
    page = re.search(r"^# (.+)$", text, re.M).group(1)
    out = []
    for part in re.split(r"^(?=#{1,2} )", text, flags=re.M):
        heading, _, body = part.strip().partition("\n")
        name = heading.lstrip("# ")
        if body.strip():
            out.append((page if name == page else f"{page}: {name}", body.strip()))
    return out


def as_vector(values):
    return "[" + ",".join(map(str, values)) + "]"


def ingest(folder, ai):
    """Replace all passages in one transaction, so readers never see a half-loaded set."""
    passages = [p for f in sorted(Path(folder).glob("*.md")) for p in split(f.read_text())]
    rows = [(t, b, as_vector(ai.embed(f"{t}\n{b}"))) for t, b in passages]
    with connect() as db:
        db.execute(SCHEMA)
        db.execute("DELETE FROM passages")
        db.cursor().executemany("INSERT INTO passages (title, body, embedding) VALUES (%s, %s, %s::vector)", rows)
    return len(rows)


def search(vector, max_distance, limit=4):
    with connect() as db:
        rows = db.execute(
            "SELECT title, body, embedding <=> %(v)s::vector AS d FROM passages ORDER BY d LIMIT %(n)s",
            {"v": as_vector(vector), "n": limit}).fetchall()
    return [(title, body) for title, body, d in rows if d <= max_distance]


def take_question(limit):
    """Count one question for today. Returns False once the daily limit is used up."""
    with connect() as db:
        return db.execute(
            "INSERT INTO usage VALUES (current_date, 1) ON CONFLICT (day) DO UPDATE "
            "SET questions = usage.questions + 1 WHERE usage.questions < %s RETURNING 1", (limit,)).fetchone() is not None
