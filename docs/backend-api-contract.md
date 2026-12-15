# Backend API contract

The backend exposes a small API surface under `/api/v1` plus webhook and health endpoints.

## Health

- `GET /health/live` returns `{ "status": "ok" }`
- `GET /health/ready` checks that the database is reachable

## OAuth

- `GET /api/v1/strava/connect` creates a single-use OAuth state and redirects to Strava
- `GET /api/v1/strava/callback` validates the callback, exchanges the authorization code, and redirects the browser to the frontend callback page with a signed session token in the URL fragment
- `GET /api/v1/strava/status` accepts that signed token as a bearer token and returns a safe summary for its athlete; missing or invalid tokens return a disconnected summary
- `PATCH /api/v1/strava/settings` updates the connection status or renaming flag
- `DELETE /api/v1/strava/connection` disables a connection and marks it deauthorized

## Webhooks

- `GET /webhooks/strava` accepts the Strava subscription challenge
- `POST /webhooks/strava` validates the payload and writes a durable queue job

## Response handling

Responses avoid OAuth token leakage. The frontend stores the signed session in an HTTP-only cookie and forwards it to the backend for status checks. The signed session expires after `USER_SESSION_TTL_SECONDS` (30 days by default).
