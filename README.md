# Docs chatbot

Answers questions about my work from the notes in `docs/`, and shows the notes each answer came from. **Try it: https://docs-chatbot-woad.vercel.app**

```
 question --> limits --> embedding --> pgvector search --> Gemini --> answer + notes used
                                             |
                                             +-- nothing relevant: "I don't know", and Gemini is not called
```

| Part | Choice |
|---|---|
| API and page | FastAPI on Vercel |
| Search | PostgreSQL with pgvector, on [Neon](https://neon.com)'s free plan |
| Models | `gemini-3.5-flash-lite` and `gemini-embedding-2`, on Google's free tier |
| Tests | GitHub Actions, with a real PostgreSQL and the real container |

It also runs on Google Cloud: `terraform/` sets up Cloud Run, Secret Manager and a GitHub login without a stored key. That version is validated on every push but is not deployed.

## How it behaves

- 200 questions a day in total. The count is in PostgreSQL, so it holds however many copies of the app run.
- Greetings and thanks get a ready-made reply, without the database or the model.
- Follow-ups work: the last three questions and answers are sent along. Chats are saved only in the visitor's browser.
- Every answer suggests up to three questions the notes can answer. They are in `app/talk.py`, one per note.
- About 6 questions a minute per visitor. Each copy of the app counts for itself, so this one is approximate.
- Unrelated questions stop at the search and never reach the language model.
- The model is told to answer only from the notes, and to ignore instructions inside a question.
- On the free tier, Google may use questions and answers to improve its products. The page asks visitors to leave out anything private.
- Google does not allow the free tier to serve visitors in the EEA, Switzerland or the UK, so the app declines questions from there.

**Status:** search, limits, errors and the container are tested on every push. Those tests use a stand-in for Gemini. Real Gemini answers were checked by hand on 23 December 2026: 13 questions, including off-topic ones, one trick question, and facts the notes do not contain. It made nothing up.

## Run it locally, without Google

```bash
docker run -d --name pg -e POSTGRES_PASSWORD=test -p 5432:5432 pgvector/pgvector:pg17
pip install -r requirements.txt
export DATABASE_URL=postgresql://postgres:test@localhost/postgres AI=offline MAX_DISTANCE=0.85
python -m app.ingest
uvicorn app.main:app --reload
```

The offline mode returns the best matching note instead of a written answer.

## Deploy

You need a PostgreSQL database that offers pgvector, and a [Gemini API key](https://aistudio.google.com/api-keys). Both have free plans.

1. Put `DATABASE_URL` and `GEMINI_API_KEY` in your shell and load the notes with `python -m app.ingest`. Run it again whenever `docs/` changes.
2. Import the repository in Vercel, add the same two values as environment variables, and deploy.

Both values are secrets, so never commit them. After the first deploy, ask a few related and unrelated questions and adjust `MAX_DISTANCE` in `app/main.py`: lower is stricter.

### On Google Cloud instead

This needs a project with billing turned on.

```bash
gcloud auth application-default login
cd terraform
terraform init
terraform apply -var project_id=YOUR_PROJECT_ID
```

Terraform asks for the connection string and a monthly amount for budget alerts. Add the values it prints in GitHub under Settings, Secrets and variables, Actions, Variables. The next push to `main` deploys it, signed in as a service account with no API key.

## Use your own notes

Replace the Markdown files in `docs/`. Each needs one `#` title, and every `##` section becomes one searchable passage. Then give each section a question in `app/talk.py`; a test checks that none is missing. The page is in `app/static/`, and the instructions for the model are in `app/ai.py`.
