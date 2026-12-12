# Database schema

The schema is intentionally compact for the first release while still using durable records for OAuth state and job processing.

## Tables

- `strava_connections`: stores a single athlete connection, encrypted tokens, expiration, scopes, and operational status
- `oauth_states`: stores browser-bound one-time OAuth state values to prevent replay and fixation attacks
- `activity_processing_jobs`: durable queue for Strava activity rename work
- `processed_webhook_events`: deduplicates webhook events and supports operational audits

## Constraints

- `strava_connections.strava_athlete_id` is unique
- `oauth_states.state_hash` is unique
- `activity_processing_jobs` has a uniqueness rule across connection, athlete, activity, and event type
- `processed_webhook_events` prevents duplicate provider event processing where a source event ID is available

## Migrations

Use Alembic from the backend directory:

```bash
python -m alembic upgrade head
```

Production deployments should explicitly run migrations before starting the API or worker processes.
