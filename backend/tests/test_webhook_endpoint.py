import unittest

from app.main import handle_strava_webhook


class WebhookEndpointTests(unittest.TestCase):
    def test_ignores_activity_update_events(self) -> None:
        result = handle_strava_webhook({"object_type": "activity", "aspect_type": "update"})

        self.assertEqual(result, {"status": "ignored"})


if __name__ == "__main__":
    unittest.main()
