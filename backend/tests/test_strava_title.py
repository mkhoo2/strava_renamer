import unittest

from app.services.strava_service import generate_activity_title


class GenerateActivityTitleTests(unittest.TestCase):
    def test_title_generation_is_idempotent_for_a_retry(self) -> None:
        activity = {
            "name": "Easy Run",
            "sport_type": "Run",
            "distance": 5000,
        }

        title = generate_activity_title(activity)
        retried_title = generate_activity_title({**activity, "name": title})

        self.assertEqual(retried_title, title)


if __name__ == "__main__":
    unittest.main()
