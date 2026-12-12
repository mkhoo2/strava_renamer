import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException
from starlette.requests import Request

from app.main import handle_strava_webhook, strava_webhook_challenge


class WebhookEndpointTests(unittest.TestCase):
    def test_strava_validation_echoes_challenge_and_logs_request(self) -> None:
        request = Request(
            {
                "type": "http",
                "query_string": b"hub.mode=subscribe&hub.verify_token=test&hub.challenge=challenge-value",
            }
        )

        with self.assertLogs("app.main", level="INFO") as captured:
            result = strava_webhook_challenge(request)

        self.assertEqual(result, {"hub.challenge": "challenge-value"})
        self.assertIn("Received Strava webhook validation request", captured.output[0])

    def test_ignores_activity_update_events(self) -> None:
        result = handle_strava_webhook({"object_type": "activity", "aspect_type": "update"})

        self.assertEqual(result, {"status": "ignored"})

    @patch("app.main.SessionLocal")
    def test_activity_create_persists_job_and_logs_success(self, session_local) -> None:
        session = MagicMock()
        session.__enter__.return_value = session
        duplicate_query = MagicMock()
        duplicate_query.filter.return_value.filter.return_value.first.return_value = None
        connection_query = MagicMock()
        connection_query.filter.return_value.first.return_value = SimpleNamespace(id="connection-id")
        session.query.side_effect = [duplicate_query, connection_query]
        session_local.return_value = session
        payload = {
            "id": 789,
            "subscription_id": 123,
            "object_type": "activity",
            "aspect_type": "create",
            "owner_id": 456,
            "object_id": 987,
        }

        with self.assertLogs("app.main", level="INFO") as captured:
            result = handle_strava_webhook(payload)

        self.assertEqual(result, {"status": "accepted"})
        session.flush.assert_called_once_with()
        session.commit.assert_called_once_with()
        job = session.add.call_args_list[-1].args[0]
        self.assertEqual(job.strava_connection_id, "connection-id")
        self.assertEqual(job.strava_athlete_id, 456)
        self.assertEqual(job.strava_activity_id, 987)
        self.assertIn("Queued Strava activity job", captured.output[-1])

    def test_rejects_create_event_missing_activity_identity(self) -> None:
        with self.assertLogs("app.main", level="WARNING") as captured:
            with self.assertRaises(HTTPException) as raised:
                handle_strava_webhook({"object_type": "activity", "aspect_type": "create"})

        self.assertEqual(raised.exception.status_code, 400)
        self.assertIn("missing identity", captured.output[0])


if __name__ == "__main__":
    unittest.main()
