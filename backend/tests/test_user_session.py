import unittest
from unittest.mock import patch

from app.services.security import build_strava_user_session, get_strava_athlete_id_from_session


class StravaUserSessionTests(unittest.TestCase):
    def test_session_resolves_its_signed_athlete_id(self) -> None:
        token = build_strava_user_session(123)

        self.assertEqual(get_strava_athlete_id_from_session(token), 123)

    def test_tampered_session_is_rejected(self) -> None:
        token = build_strava_user_session(123)
        tampered_token = token.replace("123.", "456.", 1)

        self.assertIsNone(get_strava_athlete_id_from_session(tampered_token))

    def test_expired_session_is_rejected(self) -> None:
        with (
            patch("app.services.security.settings.USER_SESSION_TTL_SECONDS", 1),
            patch("app.services.security.time.time", return_value=1000),
        ):
            token = build_strava_user_session(123)

        with patch("app.services.security.time.time", return_value=1001):
            self.assertIsNone(get_strava_athlete_id_from_session(token))

    def test_missing_or_malformed_session_is_rejected(self) -> None:
        self.assertIsNone(get_strava_athlete_id_from_session(None))
        self.assertIsNone(get_strava_athlete_id_from_session("not-a-session"))


if __name__ == "__main__":
    unittest.main()
