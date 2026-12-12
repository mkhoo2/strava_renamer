# Strava compliance notes

This implementation follows the requested OAuth-only pattern and uses only the minimal permissions needed for the service.

## Requested scopes

- `activity:read` to load the relevant activity details
- `activity:write` to rename the activity after generation

## Branding and user messaging

The frontend includes a clearly labeled, official Strava Connect button without implying Strava endorsement. The app is presented as an independent application.

## Data handling

- The browser never receives stored tokens.
- Only the backend calls Strava's OAuth and activity endpoint.
- External AI or provider integrations, if added later, should be reviewed against the current API Agreement and data-use policy before sending any Strava-derived data outside the service.

## Operational obligations

- Respect rate limits and transient failure handling.
- Use webhook-based event discovery rather than polling.
- Provide a disconnect and revoke flow.

This document reflects the implemented behavior and remains a living compliance checklist rather than formal certification.
