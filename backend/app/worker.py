from __future__ import annotations

from datetime import datetime, timezone

import httpx
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.models import ActivityProcessingJob, StravaConnection
from app.services.security import decrypt_value
from app.services.strava_service import decrypt_access_token, generate_activity_title


def claim_jobs(limit: int = 10) -> list[ActivityProcessingJob]:
    with SessionLocal() as session:
        jobs = (
            session.query(ActivityProcessingJob)
            .filter(ActivityProcessingJob.status.in_(["queued", "retry_scheduled"]))
            .filter(ActivityProcessingJob.next_attempt_at <= datetime.now(timezone.utc))
            .order_by(ActivityProcessingJob.next_attempt_at.asc())
            .limit(limit)
            .all()
        )
        for job in jobs:
            job.status = "in_progress"
            job.attempt_count += 1
        session.commit()
    return jobs


def complete_job(job: ActivityProcessingJob, *, success: bool, failure_category: str | None = None) -> None:
    with SessionLocal() as session:
        current = session.query(ActivityProcessingJob).filter(ActivityProcessingJob.id == job.id).first()
        if current is None:
            return
        current.status = "completed" if success else "failed"
        current.completed_at = datetime.now(timezone.utc)
        current.failure_category = failure_category
        session.commit()


def process_job(job: ActivityProcessingJob) -> None:
    with SessionLocal() as session:
        connection = session.query(StravaConnection).filter(StravaConnection.id == job.strava_connection_id).first()
    if connection is None:
        complete_job(job, success=False, failure_category="missing_connection")
        return

    access_token = decrypt_access_token(connection)
    activity_url = f"https://www.strava.com/api/v3/activities/{job.strava_activity_id}"
    response = httpx.get(activity_url, headers={"Authorization": f"Bearer {access_token}"}, timeout=30)
    if response.status_code == 404:
        complete_job(job, success=False, failure_category="missing_activity")
        return
    if response.status_code >= 400:
        complete_job(job, success=False, failure_category="provider_error")
        return

    payload = response.json()
    title = generate_activity_title(payload)
    patch_response = httpx.put(
        activity_url,
        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
        json={"name": title},
        timeout=30,
    )
    if patch_response.status_code >= 400:
        complete_job(job, success=False, failure_category="update_failed")
        return

    complete_job(job, success=True)


def run_worker(loop_seconds: int = 15, limit: int = 10) -> None:
    while True:
        for job in claim_jobs(limit=limit):
            process_job(job)
        import time

        time.sleep(loop_seconds)
