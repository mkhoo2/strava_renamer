# Deployment

## Production deployment notes

- Run the FastAPI service behind HTTPS.
- Set strong server-side environment variables for tokens and secrets.
- Run PostgreSQL to maintain the durable queue and persisted connection records.
- Configure cron-job.org to send a `POST` request directly to `https://api.github.com/repos/<OWNER>/<REPOSITORY>/actions/workflows/process-jobs.yml/dispatches`.
- Set the request headers `Accept: application/vnd.github+json`, `Authorization: Bearer <GITHUB_TOKEN>`, `X-GitHub-Api-Version: 2022-11-28`, and `Content-Type: application/json`. Use a fine-grained GitHub token with Actions: write permission and configure it as a secret in cron-job.org.
- Set the JSON request body to `{"ref":"main"}`, replacing `main` with the branch containing the workflow.
- Add GitHub Actions secrets `DATABASE_URL`, `STRAVA_CLIENT_ID`, `STRAVA_CLIENT_SECRET`, and `TOKEN_ENCRYPTION_KEY`. The workflow runs `python -m app.worker`, which processes a batch of at most two jobs; subsequent cron triggers process remaining and retryable jobs.
- The GitHub Actions runner must be able to reach the configured PostgreSQL database. The batch processor uses row locks to safely claim jobs.
- Use health checks for both the backend and database.

## Practical checklist

- `DATABASE_URL` points to a managed PostgreSQL instance
- `STRAVA_*` values come from the Strava app credentials
- `TOKEN_ENCRYPTION_KEY` is kept out of source control
- cron-job.org is configured with the GitHub workflow-dispatch URL, token, headers, and body
- `FRONTEND_BASE_URL` point to the public frontend deployment addresses
- Alembic migrations run before startup

The worker's retry state is persisted in the job table and picked up by later scheduled runs. Monitor the backend logs, GitHub Actions runs, and the `activity_processing_jobs` table for terminal failures.
