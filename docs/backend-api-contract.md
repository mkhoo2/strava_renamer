# Backend API contract

The backend exposes a small API surface under `/api/v1` plus webhook and health endpoints.

## Health

- `GET /health/live` returns `{ "status": "ok" }`
- `GET /health/ready` checks that the database is reachable

## OAuth

- `GET /api/v1/strava/connect` creates a single-use OAuth state and redirects to Strava
- `GET /api/v1/strava/callback` validates the callback, exchanges the authorization code, and redirects the browser to the frontend callback page
- `GET /api/v1/strava/status` returns a safe summary of the stored connection state
- `PATCH /api/v1/strava/settings` updates the connection status or renaming flag
- `DELETE /api/v1/strava/connection` disables a connection and marks it deauthorized

## Webhooks

- `GET /webhooks/strava` accepts the Strava subscription challenge
- `POST /webhooks/strava` validates the payload and writes a durable queue job
- `GET /internal/cron/process-jobs` processes a bounded queue batch and requires `Authorization: Bearer <CRON_SECRET>`

## Response handling

Responses avoid token leakage. The backend returns only minimal status information and sanitized redirects to the frontend callback page.
