# Job Ingestion Pipeline (Acdyon Assessment - Part 1)

This repository contains a production-ready job ingestion pipeline designed to demonstrate data extraction resilience, proper separation of concerns, and anti-bot mitigation strategies.

## Features
- **FastAPI Backend**: Serves endpoints to trigger ingestion and view the stored job listings.
- **SQLAlchemy + Supabase (PostgreSQL)**: Persists job listings while gracefully handling duplicate URLs (`upsert` pattern). Also supports local SQLite fallback.
- **Resilient Fetching**: Implements exponential backoff for rate-limits, XML parsing error handling, and timeout safeguards.
- **Pydantic Validation**: Ensures incoming data structurally conforms to expected job parameters.
- **Production Readiness**: Isolated database sessions for async background tasks, `pool_pre_ping` connection pooling, and standard Render native deployment.

## Environment Configuration

Create a `.env` file or set environment variables in your deployment dashboard:

```env
SOURCE_URL=https://weworkremotely.com/remote-jobs.rss
DATABASE_URL=postgresql://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres
```

*Note: If `DATABASE_URL` is omitted, it defaults to a local SQLite database (`sqlite:///./jobs.db`).*

## Running Locally

1. Create a virtual environment and install dependencies:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. Start the FastAPI server:
```bash
uvicorn app.main:app --reload
```

3. Open your browser at `http://127.0.0.1:8000/docs` to view interactive Swagger documentation.

## Triggering Ingestion & Viewing Jobs
- Trigger ingestion: `POST http://127.0.0.1:8000/api/ingest`
- View ingested jobs: `GET http://127.0.0.1:8000/api/jobs`

## Deployment on Render (Native Python)

1. Push this repository to GitHub.
2. Go to **Render Dashboard** -> **New Web Service**.
3. Connect your GitHub repository.
4. Render will automatically detect `render.yaml` or you can manually configure:
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. In **Environment Variables**, add `DATABASE_URL` with your Supabase connection string.

## Decisions Document
See `DECISIONS.md` for a complete technical write-up covering detection surfaces, ingestion strategies, resilience, and trade-offs.
