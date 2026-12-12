import unittest
from unittest.mock import patch

from fastapi import HTTPException
from starlette.requests import Request

from app.main import handle_strava_webhook, process_cron_batch


def make_request(authorization: str = "") -> Request:
    return Request(
        {
            "type": "http",
            "headers": [(b"authorization", authorization.encode("ascii"))],
        }
    )


class CronEndpointTests(unittest.TestCase):
    @patch("app.main.process_pending_jobs", return_value={"claimed": 0, "completed": 0, "failed": 0, "retry_scheduled": 0})
    @patch("app.main.settings.CRON_SECRET", "test-secret")
    def test_accepts_the_vercel_bearer_secret(self, process_jobs) -> None:
        result = process_cron_batch(make_request("Bearer test-secret"))

        process_jobs.assert_called_once_with()
        self.assertEqual(result["claimed"], 0)

    @patch("app.main.settings.CRON_SECRET", "test-secret")
    def test_rejects_an_invalid_bearer_secret(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            process_cron_batch(make_request("Bearer incorrect"))

        self.assertEqual(raised.exception.status_code, 401)

    @patch("app.main.settings.CRON_SECRET", "")
    def test_reports_missing_cron_configuration(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            process_cron_batch(make_request())

        self.assertEqual(raised.exception.status_code, 503)

    def test_ignores_activity_update_events(self) -> None:
        result = handle_strava_webhook({"object_type": "activity", "aspect_type": "update"})

        self.assertEqual(result, {"status": "ignored"})


if __name__ == "__main__":
    unittest.main()
