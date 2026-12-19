import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.services.strava_service import ActivityContent
from app.worker import MAX_BATCH_SIZE, claim_jobs, process_job, process_pending_jobs


class ProcessPendingJobsTests(unittest.TestCase):
    @patch("app.worker.process_pending_jobs", return_value={"claimed": 1, "completed": 1, "failed": 0, "retry_scheduled": 0})
    @patch("builtins.print")
    def test_command_line_entrypoint_runs_a_batch(self, print_result, process_jobs) -> None:
        from app.worker import main

        main()

        process_jobs.assert_called_once_with()
        print_result.assert_called_once_with(
            '{"claimed": 1, "completed": 1, "failed": 0, "retry_scheduled": 0}'
        )

    @patch("app.worker.process_job", side_effect=["completed", "retry_scheduled"])
    @patch("app.worker.claim_jobs")
    def test_processes_only_the_claimed_batch(self, claim_jobs, process_job) -> None:
        jobs = [SimpleNamespace(id="one"), SimpleNamespace(id="two")]
        claim_jobs.return_value = jobs

        result = process_pending_jobs()

        claim_jobs.assert_called_once_with(limit=2)
        process_job.assert_any_call(jobs[0])
        process_job.assert_any_call(jobs[1])
        self.assertEqual(
            result,
            {"claimed": 2, "completed": 1, "failed": 0, "retry_scheduled": 1},
        )

    @patch("app.worker.complete_job", return_value="retry_scheduled")
    @patch("app.worker.process_job", side_effect=RuntimeError("temporary failure"))
    @patch("app.worker.claim_jobs")
    def test_schedules_unexpected_job_errors_for_retry(
        self,
        claim_jobs,
        process_job,
        complete_job,
    ) -> None:
        job = SimpleNamespace(id="one")
        claim_jobs.return_value = [job]

        result = process_pending_jobs()

        complete_job.assert_called_once_with(
            job,
            success=False,
            failure_category="worker_error",
            retryable=True,
        )
        self.assertEqual(
            result,
            {"claimed": 1, "completed": 0, "failed": 0, "retry_scheduled": 1},
        )

    def test_rejects_a_batch_larger_than_the_configured_maximum(self) -> None:
        with self.assertRaises(ValueError):
            claim_jobs(limit=MAX_BATCH_SIZE + 1)

    def test_updates_strava_title_and_description_together(self) -> None:
        job = SimpleNamespace(
            id="job",
            strava_connection_id="connection",
            strava_activity_id=123,
        )
        connection = SimpleNamespace(status="connected", renaming_enabled=True)

        with patch("app.worker.SessionLocal") as session_local:
            session = session_local.return_value.__enter__.return_value
            session.query.return_value.filter.return_value.first.return_value = connection
            with (
                patch("app.worker.refresh_connection_if_needed", return_value=True),
                patch("app.worker.decrypt_access_token", return_value="token"),
                patch(
                    "app.worker.httpx.get",
                    return_value=SimpleNamespace(
                        status_code=200,
                        json=lambda: {"name": "Easy Run", "description": "Original description"},
                    ),
                ),
                patch(
                    "app.worker.generate_activity_content",
                    return_value=ActivityContent(
                        title="Run: A strong finish",
                        description="You finished with strength.",
                    ),
                ) as generate_content,
                patch("app.worker.httpx.put", return_value=SimpleNamespace(status_code=200)) as update,
                patch("app.worker.complete_job", return_value="completed") as complete,
            ):
                status = process_job(job)

        self.assertEqual(status, "completed")
        generate_content.assert_called_once_with(
            {"name": "Easy Run", "description": "Original description"},
            access_token="token",
            activity_id=123,
        )
        update.assert_called_once()
        self.assertEqual(
            update.call_args.kwargs["json"],
            {
                "name": "Run: A strong finish",
                "description": "You finished with strength.",
            },
        )
        complete.assert_called_once_with(job, success=True)


if __name__ == "__main__":
    unittest.main()
