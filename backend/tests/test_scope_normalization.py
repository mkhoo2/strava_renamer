import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.config import Settings
from app.services.strava_service import get_connection_summary, normalize_scope_value


class ScopeNormalizationTests(unittest.TestCase):
    def test_splits_space_delimited_scopes_returned_by_strava(self) -> None:
        scopes = normalize_scope_value("activity:read activity:write read")

        self.assertEqual(scopes, ["activity:read", "activity:write", "read"])

    def test_splits_scopes_in_a_list_when_strava_returns_one_combined_item(self) -> None:
        scopes = normalize_scope_value(["activity:read activity:write read"])

        self.assertEqual(scopes, ["activity:read", "activity:write", "read"])

    def test_required_scopes_accept_commas_and_spaces_as_separators(self) -> None:
        settings = Settings(STRAVA_SCOPES="activity:read,activity:write read")

        self.assertEqual(settings.required_scopes, ["activity:read", "activity:write", "read"])

    @patch("app.services.strava_service.settings.STRAVA_SCOPES", "activity:read,activity:write read")
    @patch("app.services.strava_service.SessionLocal")
    def test_connection_summary_normalizes_scopes_already_saved_as_one_string(self, session_local) -> None:
        session = MagicMock()
        session.__enter__.return_value = session
        session.query.return_value.filter.return_value.order_by.return_value.first.return_value = SimpleNamespace(
            status="connected",
            renaming_enabled=True,
            granted_scopes=["activity:read activity:write read"],
            strava_athlete_id=123,
        )
        session_local.return_value = session

        summary = get_connection_summary(123)

        self.assertTrue(summary["connected"])
        self.assertEqual(summary["scopes"], ["activity:read", "activity:write", "read"])
        self.assertEqual(summary["missing_scopes"], [])

    @patch("app.services.strava_service.SessionLocal")
    def test_connection_summary_without_athlete_id_does_not_use_latest_connection(self, session_local) -> None:
        summary = get_connection_summary()

        self.assertFalse(summary["connected"])
        self.assertEqual(summary["status"], "not_connected")
        self.assertIsNone(summary["athlete_id"])
        session_local.assert_not_called()


if __name__ == "__main__":
    unittest.main()
