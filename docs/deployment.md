# Deployment

## Production deployment notes

- Run the FastAPI service behind HTTPS.
- Set strong server-side environment variables for tokens and secrets.
- Run PostgreSQL to maintain the durable queue and persisted connection records.
- Deploy the worker as a separate process rather than in-process background work.
- Use health checks for both the backend and database.

## Practical checklist

- `DATABASE_URL` points to a managed PostgreSQL instance
- `STRAVA_*` values come from the Strava app credentials
- `TOKEN_ENCRYPTION_KEY` is kept out of source control
- `FRONTEND_BASE_URL` point to the public frontend deployment addresses
- Alembic migrations run before startup

The current implementation is safe for local development and clear for production deployment, but a real deployment still requires a valid Strava developer registration and public HTTPS endpoints.
