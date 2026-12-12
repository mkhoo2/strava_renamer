# Deployment

## Production deployment notes

- Run the FastAPI service behind HTTPS.
- Set strong server-side environment variables for tokens and secrets.
- Run PostgreSQL to maintain the durable queue and persisted connection records.
- Configure the Vercel project root directory as `backend` so it loads `backend/vercel.json`.
- Set a random, header-safe `CRON_SECRET` in the Vercel Production environment. Vercel sends it as a bearer token to the scheduled endpoint.
- The Vercel Cron schedule invokes `/internal/cron/process-jobs` once per minute. Each invocation processes at most two jobs and exits; transient failures are retried by later invocations.
- Use health checks for both the backend and database.

## Practical checklist

- `DATABASE_URL` points to a managed PostgreSQL instance
- `STRAVA_*` values come from the Strava app credentials
- `TOKEN_ENCRYPTION_KEY` is kept out of source control
- `CRON_SECRET` is configured in Vercel Production
- `FRONTEND_BASE_URL` point to the public frontend deployment addresses
- Alembic migrations run before startup

Vercel Cron does not automatically retry failed invocations; retry state is persisted in the job table and picked up by later scheduled runs. Monitor the function logs and the `activity_processing_jobs` table for terminal failures.
