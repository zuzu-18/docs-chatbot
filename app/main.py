import logging
import os
import time
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import ai, store

DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", 200))
PER_MINUTE = int(os.environ.get("PER_MINUTE", 6))
MAX_DISTANCE = float(os.environ.get("MAX_DISTANCE", 0.5))
UNKNOWN = "I don't know. I can only answer questions about Pradeep's work and projects."

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
model = ai.load()
recent = defaultdict(deque)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=300)


def limit_visitor(request):
    # Cloud Run adds the real address last. Anything before it can be faked.
    visitor = request.headers.get("x-forwarded-for", request.client.host).split(",")[-1].strip()
    now = time.monotonic()
    for key in [k for k, v in recent.items() if v[-1] < now - 60]:
        del recent[key]
    times = recent[visitor]
    while times and times[0] < now - 60:
        times.popleft()
    if len(times) >= PER_MINUTE:
        raise HTTPException(429, "That's a lot of questions. Please wait a minute.")
    times.append(now)


@app.post("/ask")
def ask(q: Question, request: Request):
    limit_visitor(request)
    try:
        if not store.take_question(DAILY_LIMIT):
            raise HTTPException(429, "The daily limit has been reached. Please come back tomorrow.")
        found = store.search(model.embed(q.question, question=True), MAX_DISTANCE)
        if not found:  # Nothing relevant, so the language model is not called at all.
            return {"answer": UNKNOWN, "sources": [], "notes": []}
        answer = model.answer(q.question, [f"{title}\n{body}" for title, body in found])
        return {"answer": answer or UNKNOWN, "sources": [title for title, _ in found],
                "notes": [{"title": title, "text": body} for title, body in found]}
    except HTTPException:
        raise
    except Exception:
        logging.exception("Could not answer")
        raise HTTPException(503, "The assistant is unavailable right now. Please try again later.")


@app.get("/healthz")
def healthz():
    return {"ok": True}


app.mount("/", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static"), html=True))
