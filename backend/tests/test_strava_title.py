import unittest
from unittest.mock import patch

from app.services.strava_service import generate_activity_content


class GenerateActivityContentTests(unittest.TestCase):
    @patch("app.services.strava_service.settings.GEMINI_API_KEY", "")
    def test_fallback_keeps_existing_description_and_is_idempotent(self) -> None:
        activity = {
            "name": "Easy Run",
            "sport_type": "Run",
            "distance": 5000,
            "description": "A steady afternoon session.",
        }

        content = generate_activity_content(activity)
        retried_content = generate_activity_content(
            {**activity, "name": content.title, "description": content.description}
        )

        self.assertEqual(content.title, "Run: Easy Run · 5.0 km")
        self.assertEqual(content.description, activity["description"])
        self.assertEqual(retried_content, content)

    @patch("app.services.strava_service.genai.Client")
    @patch("app.services.strava_service.settings.GEMINI_API_KEY", "test-key")
    @patch("app.services.strava_service.settings.GEMINI_MODEL", "test-model")
    def test_generates_title_and_description_with_gemini(self, client_factory) -> None:
        client = client_factory.return_value.__enter__.return_value
        client.models.generate_content.return_value.text = (
            '{"title":"A strong finish",'
            '"description":"You climbed 120 meters and finished with strength."}'
        )
        activity = {
            "name": "Easy Run",
            "sport_type": "Run",
            "distance": 5000,
            "total_elevation_gain": 120,
        }

        content = generate_activity_content(activity)
        retried_content = generate_activity_content(
            {**activity, "name": content.title, "description": content.description}
        )

        self.assertEqual(content.title, "Run: A strong finish · 5.0 km")
        self.assertEqual(content.description, "You climbed 120 meters and finished with strength.")
        self.assertEqual(retried_content, content)
        client_factory.assert_called_once()
        self.assertEqual(client_factory.call_args.kwargs["api_key"], "test-key")
        request = client.models.generate_content.call_args.kwargs
        self.assertEqual(request["model"], "test-model")
        self.assertIn("Activity details:", request["contents"])
        self.assertEqual(request["config"].temperature, 0.8)
        self.assertEqual(request["config"].max_output_tokens, 512)
        self.assertEqual(request["config"].response_mime_type, "application/json")
        self.assertEqual(
            request["config"].response_json_schema["required"],
            ["title", "description"],
        )

    @patch("app.services.strava_service.genai.Client")
    @patch("app.services.strava_service.settings.GEMINI_API_KEY", "test-key")
    @patch("app.services.strava_service.settings.GEMINI_MODEL", "test-model")
    def test_falls_back_when_gemini_response_is_invalid(self, client_factory) -> None:
        client = client_factory.return_value.__enter__.return_value
        client.models.generate_content.return_value.text = "not valid JSON"
        activity = {
            "name": "Easy Run",
            "sport_type": "Run",
            "distance": 5000,
            "description": "Keep the original notes.",
        }

        content = generate_activity_content(activity)

        self.assertEqual(content.title, "Run: Easy Run · 5.0 km")
        self.assertEqual(content.description, activity["description"])
        client.models.generate_content.assert_called_once()

    @patch("app.services.strava_service.genai.Client")
    @patch("app.services.strava_service.settings.GEMINI_API_KEY", "test-key")
    @patch("app.services.strava_service.settings.GEMINI_MODEL", "test-model")
    def test_falls_back_when_gemini_response_is_truncated(self, client_factory) -> None:
        client = client_factory.return_value.__enter__.return_value
        client.models.generate_content.return_value.text = '{"title":'
        activity = {
            "name": "Easy Run",
            "sport_type": "Run",
            "distance": 5000,
            "description": "Keep the original notes.",
        }

        content = generate_activity_content(activity)

        self.assertEqual(content.title, "Run: Easy Run · 5.0 km")
        self.assertEqual(content.description, activity["description"])


if __name__ == "__main__":
    unittest.main()
