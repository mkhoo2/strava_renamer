# Strava Renamer

A Strava OAuth-only activity-renaming service built around a Next.js frontend and a FastAPI backend with PostgreSQL-backed durable processing.

## Architecture

- Frontend: Next.js App Router for landing page, callback states, dashboard shell, privacy, and terms
- Backend: FastAPI with SQLAlchemy 2, Alembic, and Pydantic v2
- Durable queue: PostgreSQL tables for OAuth state, Strava connections, and asynchronous activity jobs
- Worker: a bounded batch processor invoked by GitHub Actions to claim jobs, call the Strava API, and write status updates; cron-job.org dispatches the workflow directly through GitHub's API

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
   - `cp backend/.env.example backend/.env`
   - `cp frontend/.env.example frontend/.env.local` and set `BACKEND_BASE_URL`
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

See `backend/.env.example` and `frontend/.env.example` for placeholders.

The API reads the following server-side values:

- `DATABASE_URL`
- `STRAVA_CLIENT_ID`
- `STRAVA_CLIENT_SECRET`
- `STRAVA_REDIRECT_URI`
- `STRAVA_SCOPES`
- `OPENROUTER_API_KEY` (optional; uses a deterministic title and retains the current description when unset or unavailable)
- `OPENROUTER_MODEL` (required when `OPENROUTER_API_KEY` is set; use an OpenRouter model ID that supports structured outputs)
- `FRONTEND_BASE_URL`
- `TOKEN_ENCRYPTION_KEY`
- `SESSION_TTL_SECONDS`
- `USER_SESSION_TTL_SECONDS` (optional; defaults to 30 days for the browser's Strava connection session)

The frontend reads `BACKEND_BASE_URL` from `frontend/.env.local` in development or the frontend deployment environment in production. Set it to the backend's absolute HTTP(S) origin (for example, `https://api.example.com`, with no path). The Connect button reads this value at request time, so it can be changed without rebuilding the frontend.

Do not add Strava or OpenRouter API keys to `NEXT_PUBLIC_*` variables.

## Notes and known limitations

- This initial implementation provides the required architecture and the main OAuth and worker flow, but production Strava registration and webhook subscriptions still require valid developer credentials.
- Local development defaults to a SQLite-compatible fallback if `DATABASE_URL` is not configured; PostgreSQL is the intended production database.
- In production, configure cron-job.org to call GitHub's workflow-dispatch API directly. See `docs/deployment.md` for the required URL, headers, and request body.
- The webhook only writes jobs to the durable queue; each worker run processes a bounded batch and schedules retries for transient failures.
- When configured, OpenRouter generates a motivational activity title and description in one request. If it is unavailable, the service keeps the existing description and uses the deterministic title format.

## Documentation

See the files in the `docs/` directory for deeper detail on architecture, API contracts, database schema, OAuth setup, deployment, and compliance.
