import json
import unittest
from unittest.mock import patch

from app.services.strava_service import _generate_gemini_activity_content


class GenerateGeminiActivityContextTests(unittest.TestCase):
    @patch("app.services.strava_service.genai.Client")
    @patch("app.services.strava_service.httpx.get")
    def test_includes_decoded_route_and_compact_recording_context(self, get, client_factory) -> None:
        client = client_factory.return_value.__enter__.return_value
        client.interactions.create.return_value.output_text = (
            '{"title":"A strong finish","description":"You held a steady effort to the end."}'
        )
        response = get.return_value
        response.json.return_value = {
            "time": {"data": [0, 60]},
            "latlng": {"data": [[38.5, -120.2], [40.7, -120.95]]},
            "altitude": {"data": [100, 120]},
            "velocity_smooth": {"data": [3.0, 4.0]},
            "heartrate": {"data": [130, 150]},
            "watts": {"data": [200, 240]},
        }

        _generate_gemini_activity_content(
            {
                "id": 123,
                "name": "Easy Run",
                "map": {"summary_polyline": "_p~iF~ps|U_ulLnnqC_mqNvxq`@"},
            },
            "test-key",
            "test-model",
            access_token="access-token",
            activity_id=123,
        )

        get.assert_called_once_with(
            "https://www.strava.com/api/v3/activities/123/streams",
            headers={"Authorization": "Bearer access-token"},
            params={
                "keys": "time,latlng,altitude,velocity_smooth,heartrate,watts",
                "key_by_type": "true",
            },
            timeout=30,
        )
        prompt = client.interactions.create.call_args.kwargs["input"]
        context = json.loads(prompt.split("Activity context:\n", maxsplit=1)[1])
        self.assertEqual(
            context["route_coordinates"],
            [[38.5, -120.2], [40.7, -120.95], [43.252, -126.453]],
        )
        self.assertEqual(context["recording"]["point_count"], 2)
        self.assertEqual(
            context["recording"]["metrics"]["heart_rate_bpm"],
            {"min": 130, "max": 150, "avg": 140},
        )
        self.assertEqual(context["recording"]["samples"][1]["power_w"], 240)

    @patch("app.services.strava_service.genai.Client")
    @patch("app.services.strava_service.httpx.get")
    def test_missing_route_and_recording_are_empty_context(self, get, client_factory) -> None:
        client = client_factory.return_value.__enter__.return_value
        client.interactions.create.return_value.output_text = (
            '{"title":"A steady day","description":"You got out and kept moving."}'
        )
        get.return_value.json.return_value = {}

        _generate_gemini_activity_content(
            {"id": 123, "name": "Workout"},
            "test-key",
            "test-model",
            access_token="access-token",
            activity_id=123,
        )

        prompt = client.interactions.create.call_args.kwargs["input"]
        context = json.loads(prompt.split("Activity context:\n", maxsplit=1)[1])
        self.assertEqual(context["route_coordinates"], [])
        self.assertEqual(context["recording"], {})


if __name__ == "__main__":
    unittest.main()
