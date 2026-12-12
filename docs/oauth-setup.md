# OAuth setup

Register an app in the Strava developer dashboard and configure the redirect URI to match the backend callback URL.

## Required values

- `STRAVA_CLIENT_ID`
- `STRAVA_CLIENT_SECRET`
- `STRAVA_REDIRECT_URI`
- `STRAVA_SCOPES`

The implementation requests only:

- `activity:read`
- `activity:write`

These permissions are required for reading the relevant activity and updating its name after generation.

## Common issues

- Redirect mismatch: ensure the callback URL matches the exact value configured in the Strava app
- Missing permission: re-authorize and confirm the scopes were granted
- State mismatch: ensure the browser cookie and callback state value match the one stored by the backend
- Expired state: use a fresh connection attempt if the session has expired
