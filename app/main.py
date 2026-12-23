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
# Tried on 20 real questions: related ones scored up to 0.394, off-topic ones from 0.417.
MAX_DISTANCE = float(os.environ.get("MAX_DISTANCE", 0.41))
# Google's terms do not allow the free tier to serve visitors in the EEA, Switzerland or the UK.
FREE_TIER_EXCLUDES = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE "
                         "IS LI NO CH GB".split())
UNKNOWN = "I don't know. I can only answer questions about Pradeep's work and projects."

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
model = ai.load()
recent = defaultdict(deque)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=300)


def check_country(request):
    # Vercel adds this header. It is missing elsewhere, where the free tier is not used.
    if request.headers.get("x-vercel-ip-country", "") in FREE_TIER_EXCLUDES:
        raise HTTPException(451, "The assistant isn't available in your country. The notes are on GitHub, "
                                 "at github.com/zuzu-18/docs-chatbot.")


def limit_visitor(request):
    # Vercel and Cloud Run put the real address last. Anything before it can be faked.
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
    check_country(request)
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
