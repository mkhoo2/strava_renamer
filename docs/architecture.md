# Architecture

The repository uses a small monorepo split between a Next.js frontend and a FastAPI backend.

## Components

- Frontend: landing page, callback, privacy, terms, and dashboard shell
- Backend: OAuth handling, token exchange, Strava API calls, and durable queue
- Database: PostgreSQL in production with SQLAlchemy models and Alembic migrations
- Job processing: bounded batches invoked by GitHub Actions

## OAuth flow

1. The user clicks the Connect with Strava button.
2. The backend creates an OAuth state token and stores a one-time browser session binding.
3. The browser is sent to Strava's authorization endpoint.
4. Strava redirects back to the backend callback.
5. The backend validates the state, exchanges the code, confirms the granted scopes, and stores encrypted tokens.
6. The frontend receives a clean redirect to a callback page that communicates the result without exposing the authorization code.

## Security boundaries

- The browser never sees access or refresh tokens.
- Tokens are encrypted before persistence.
- The application does not trust caller-supplied athlete IDs for authorization.
- The batch processor uses the stored OAuth connection to fetch activity details and update titles.

## Job-processing lifecycle

- Webhook events are accepted quickly and persisted to the durable queue.
- cron-job.org dispatches the GitHub Actions workflow directly; the worker claims a bounded number of pending jobs using database row locks.
- Retryable failures are scheduled with bounded attempts and exponential backoff; stale in-progress jobs are recovered.
