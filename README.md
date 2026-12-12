# Strava Renamer

A Strava OAuth-only activity-renaming service built around a Next.js frontend and a FastAPI backend with PostgreSQL-backed durable processing.

## Architecture

- Frontend: Next.js App Router for landing page, callback states, dashboard shell, privacy, and terms
- Backend: FastAPI with SQLAlchemy 2, Alembic, and Pydantic v2
- Durable queue: PostgreSQL tables for OAuth state, Strava connections, and asynchronous activity jobs
- Worker: a separate processing loop for claiming jobs, calling the Strava API, and writing status updates

## Local setup

1. Install frontend dependencies:
   - `cd frontend`
   - `pnpm install`
2. Create the backend virtual environment and install dependencies:
   - `cd backend`
   - `python -m venv .venv`
   - `./.venv/Scripts/python -m pip install -U pip`
   - `./.venv/Scripts/python -m pip install -e .`
3. Create environment files from the examples and populate them with your Strava developer credentials:
   - `cp .env.example backend/.env` and `cp .env.example .env`
4. Start PostgreSQL and ensure the configured database exists.
5. Run migrations:
   - `cd backend`
   - `./.venv/Scripts/python -m alembic upgrade head`
6. Start the backend:
   - `./.venv/Scripts/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
7. Start the frontend:
   - `cd frontend`
   - `pnpm dev`
8. Open http://localhost:3000

## Required environment variables

See `.env.example` in the repo root and `backend/.env.example` for placeholders.

The API reads the following server-side values:

- `DATABASE_URL`
- `STRAVA_CLIENT_ID`
- `STRAVA_CLIENT_SECRET`
- `STRAVA_REDIRECT_URI`
- `STRAVA_SCOPES`
- `FRONTEND_BASE_URL`
- `TOKEN_ENCRYPTION_KEY`
- `SESSION_TTL_SECONDS`

Do not add Strava secrets to `NEXT_PUBLIC_*` variables.

## Notes and known limitations

- This initial implementation provides the required architecture and the main OAuth and worker flow, but production Strava registration and webhook subscriptions still require valid developer credentials.
- Local development defaults to a SQLite-compatible fallback if `DATABASE_URL` is not configured; PostgreSQL is the intended production database.
- The worker is intentionally separated from the webhook endpoint and uses a durable queue table to avoid in-process-only task execution.

## Documentation

See the files in the `docs/` directory for deeper detail on architecture, API contracts, database schema, OAuth setup, deployment, and compliance.
