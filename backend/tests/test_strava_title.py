import unittest
from unittest.mock import patch

from app.services.strava_service import generate_activity_content


class GenerateActivityContentTests(unittest.TestCase):
    @patch("app.services.strava_service.settings.OPENROUTER_API_KEY", "")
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

    @patch("app.services.strava_service.httpx.Client")
    @patch("app.services.strava_service.settings.OPENROUTER_API_KEY", "test-key")
    @patch("app.services.strava_service.settings.OPENROUTER_MODEL", "test-model")
    def test_generates_title_and_description_in_one_request(self, client_factory) -> None:
        client = client_factory.return_value.__enter__.return_value
        client.post.return_value.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": (
                            '{"title":"A strong finish",'
                            '"description":"You climbed 120 meters and finished with strength."}'
                        )
                    }
                }
            ]
        }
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
        client.post.assert_called_once()
        request = client.post.call_args
        self.assertEqual(request.args[0], "https://openrouter.ai/api/v1/chat/completions")
        self.assertEqual(request.kwargs["headers"]["Authorization"], "Bearer test-key")
        body = request.kwargs["json"]
        self.assertEqual(body["model"], "test-model")
        self.assertEqual(body["messages"][0]["role"], "user")
        self.assertIn("Activity details:", body["messages"][0]["content"])
        self.assertEqual(body["temperature"], 0.8)
        self.assertEqual(body["max_tokens"], 512)
        self.assertEqual(body["reasoning"], {"effort": "minimal", "exclude": True})
        self.assertEqual(body["response_format"]["type"], "json_schema")
        self.assertTrue(body["response_format"]["json_schema"]["strict"])
        self.assertEqual(
            body["response_format"]["json_schema"]["schema"]["required"],
            ["title", "description"],
        )

    @patch("app.services.strava_service.httpx.Client")
    @patch("app.services.strava_service.settings.OPENROUTER_API_KEY", "test-key")
    @patch("app.services.strava_service.settings.OPENROUTER_MODEL", "test-model")
    def test_falls_back_when_openrouter_response_is_invalid(self, client_factory) -> None:
        client = client_factory.return_value.__enter__.return_value
        client.post.return_value.json.return_value = {
            "choices": [{"message": {"content": "not valid JSON"}}]
        }
        activity = {
            "name": "Easy Run",
            "sport_type": "Run",
            "distance": 5000,
            "description": "Keep the original notes.",
        }

        content = generate_activity_content(activity)

        self.assertEqual(content.title, "Run: Easy Run · 5.0 km")
        self.assertEqual(content.description, activity["description"])
        client.post.assert_called_once()

    @patch("app.services.strava_service.httpx.Client")
    @patch("app.services.strava_service.settings.OPENROUTER_API_KEY", "test-key")
    @patch("app.services.strava_service.settings.OPENROUTER_MODEL", "test-model")
    def test_falls_back_when_openrouter_response_hits_token_limit(self, client_factory) -> None:
        client = client_factory.return_value.__enter__.return_value
        client.post.return_value.json.return_value = {
            "choices": [
                {
                    "finish_reason": "length",
                    "message": {"content": "Here is the requested JSON"},
                }
            ]
        }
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
