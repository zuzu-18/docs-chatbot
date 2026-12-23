# Docs chatbot

Answers questions about my work from the notes in `docs/`, and shows the notes each answer came from.

```
 question --> limits --> embedding --> pgvector search --> Gemini --> answer + notes used
                                             |
                                             +-- nothing relevant: "I don't know", and Gemini is not called
```

| Part | Choice |
|---|---|
| API and page | Cloud Run, FastAPI |
| Search | PostgreSQL with pgvector, on [Neon](https://neon.com)'s free plan or any other host |
| Models | `gemini-3.5-flash-lite` and `gemini-embedding-2` on Google Cloud |
| Infrastructure | Terraform |
| CI/CD | GitHub Actions, signed in with Workload Identity Federation |

## Keeping the bill and the answers under control

- 200 questions a day in total and 6 a minute per visitor, both adjustable.
- One Cloud Run instance at most.
- Budget emails at 50%, 90% and 100%. A budget only warns; the daily limit is what stops spending on the models.
- No API key: the app signs in as its own service account, which can only use the models, its database and one secret.
- The model is told to answer only from the notes, and to ignore instructions inside a question.

**Cost:** close to free while nobody uses it. Cloud Run scales to zero, and the free database sleeps after five idle minutes, so the first question after a break takes a little longer. It used to run on Cloud SQL, which is billed for as long as it exists.

**Status:** search, limits, errors and the container are tested on every push against a real PostgreSQL with pgvector. Those tests use a stand-in for Gemini, so real answers have not been tested, and it has not been deployed yet. After the first deploy, check a few related and unrelated questions and adjust `MAX_DISTANCE` in `app/main.py`: lower is stricter.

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

You need:

- A Google Cloud project with billing turned on. Cloud Shell already has `gcloud` and Terraform.
- A PostgreSQL database that offers pgvector. On Neon, create a project and copy its connection string.

```bash
gcloud auth application-default login
cd terraform
terraform init
terraform apply -var project_id=YOUR_PROJECT_ID
```

Terraform asks for the connection string and a monthly amount for budget alerts. The string is a password: it is kept in Secret Manager and in your local Terraform state, so never commit either.

Add the printed values in GitHub under Settings, Secrets and variables, Actions, Variables. The next push to `main` builds the image, loads the notes and deploys the chatbot.

## Use your own notes

Replace the Markdown files in `docs/`. Each needs one `#` title, and every `##` section becomes one searchable passage. The page's title and example questions are in `app/static/index.html`, and the instructions for the model are in `app/ai.py`.
