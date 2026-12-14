import unittest
from unittest.mock import patch

from app.services.strava_service import (
    GeminiActivityContent,
    generate_activity_content,
)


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
    def test_generates_title_and_description_in_one_request(self, client_factory) -> None:
        client = client_factory.return_value.__enter__.return_value
        client.models.generate_content.return_value.parsed = GeminiActivityContent(
            title="A strong finish",
            description="You climbed 120 meters and finished with strength.",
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
        client.models.generate_content.assert_called_once()
        request = client.models.generate_content.call_args.kwargs
        self.assertEqual(request["model"], "test-model")
        self.assertIs(request["config"].response_schema, GeminiActivityContent)

    @patch(
        "app.services.strava_service._generate_gemini_activity_title",
        side_effect=ValueError("invalid response"),
    )
    @patch("app.services.strava_service.settings.GEMINI_API_KEY", "test-key")
    def test_falls_back_when_gemini_response_is_invalid(self, generate_gemini) -> None:
        activity = {
            "name": "Easy Run",
            "sport_type": "Run",
            "distance": 5000,
            "description": "Keep the original notes.",
        }

        content = generate_activity_content(activity)

        self.assertEqual(content.title, "Run: Easy Run · 5.0 km")
        self.assertEqual(content.description, activity["description"])
        generate_gemini.assert_called_once()


if __name__ == "__main__":
    unittest.main()
