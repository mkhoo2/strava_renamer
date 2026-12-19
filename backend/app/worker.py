from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

import httpx

from app.config import settings
from app.db import SessionLocal
from app.models import ActivityProcessingJob, StravaConnection
from app.services.strava_service import (
    decrypt_access_token,
    generate_activity_content,
    refresh_connection_if_needed,
)

logger = logging.getLogger(__name__)
DEFAULT_BATCH_SIZE = 2
MAX_BATCH_SIZE = 3
STALE_JOB_AFTER = timedelta(minutes=15)


def claim_jobs(limit: int = DEFAULT_BATCH_SIZE) -> list[ActivityProcessingJob]:
    if limit < 1 or limit > MAX_BATCH_SIZE:
        raise ValueError(f"limit must be between 1 and {MAX_BATCH_SIZE}")

    now = datetime.now(timezone.utc)
    with SessionLocal() as session:
        stale_jobs = (
            session.query(ActivityProcessingJob)
            .filter(ActivityProcessingJob.status == "in_progress")
            .filter(ActivityProcessingJob.updated_at < now - STALE_JOB_AFTER)
            .with_for_update(skip_locked=True)
            .all()
        )
        for job in stale_jobs:
            logger.warning(
                "Recovering stale activity job %s (attempt %d/%d)",
                job.id,
                job.attempt_count,
                job.max_attempts,
            )
            job.failure_category = "worker_timeout"
            job.updated_at = now
            if job.attempt_count >= job.max_attempts:
                job.status = "failed"
                job.completed_at = now
            else:
                job.status = "retry_scheduled"
                job.next_attempt_at = now
                job.completed_at = None

        jobs = (
            session.query(ActivityProcessingJob)
            .filter(ActivityProcessingJob.status.in_(["queued", "retry_scheduled"]))
            .filter(ActivityProcessingJob.next_attempt_at <= now)
            .order_by(ActivityProcessingJob.next_attempt_at.asc())
            .with_for_update(skip_locked=True)
            .limit(limit)
            .all()
        )
        for job in jobs:
            job.status = "in_progress"
            job.attempt_count += 1
            job.updated_at = now
        session.commit()
    return jobs


def complete_job(
    job: ActivityProcessingJob,
    *,
    success: bool,
    failure_category: str | None = None,
    retryable: bool = False,
) -> str:
    now = datetime.now(timezone.utc)
    with SessionLocal() as session:
        current = session.query(ActivityProcessingJob).filter(ActivityProcessingJob.id == job.id).first()
        if current is None:
            return "missing"
        if success:
            current.status = "completed"
            current.completed_at = now
            current.failure_category = None
        elif retryable and current.attempt_count < current.max_attempts:
            delay_exponent = min(max(current.attempt_count - 1, 0), 6)
            delay_seconds = min(60 * (2**delay_exponent), 3600)
            current.status = "retry_scheduled"
            current.next_attempt_at = now + timedelta(seconds=delay_seconds)
            current.completed_at = None
            current.failure_category = failure_category
        else:
            current.status = "failed"
            current.completed_at = now
            current.failure_category = failure_category
        current.updated_at = now
        session.commit()
        return current.status


def process_job(job: ActivityProcessingJob) -> str:
    with SessionLocal() as session:
        connection = session.query(StravaConnection).filter(StravaConnection.id == job.strava_connection_id).first()
    if connection is None or connection.status != "connected" or not connection.renaming_enabled:
        return complete_job(job, success=False, failure_category="inactive_connection")

    if not refresh_connection_if_needed(connection):
        return complete_job(job, success=False, failure_category="token_refresh_failed")
    access_token = decrypt_access_token(connection)
    activity_url = f"https://www.strava.com/api/v3/activities/{job.strava_activity_id}"
    try:
        response = httpx.get(activity_url, headers={"Authorization": f"Bearer {access_token}"}, timeout=30)
    except httpx.RequestError:
        return complete_job(job, success=False, failure_category="provider_unavailable", retryable=True)
    if response.status_code == 404:
        return complete_job(job, success=False, failure_category="missing_activity", retryable=True)
    if response.status_code >= 400:
        retryable = response.status_code in (408, 429) or response.status_code >= 500
        return complete_job(job, success=False, failure_category="provider_error", retryable=retryable)

    payload = response.json()
    content = generate_activity_content(
        payload,
        access_token=access_token,
        activity_id=job.strava_activity_id,
    )
    update_payload = {"name": content.title}
    if content.description is not None:
        update_payload["description"] = content.description
    if all(payload.get(key) == value for key, value in update_payload.items()):
        return complete_job(job, success=True)
    try:
        patch_response = httpx.put(
            activity_url,
            headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
            json=update_payload,
            timeout=30,
        )
    except httpx.RequestError:
        return complete_job(job, success=False, failure_category="provider_unavailable", retryable=True)
    if patch_response.status_code >= 400:
        retryable = patch_response.status_code in (408, 429) or patch_response.status_code >= 500
        return complete_job(job, success=False, failure_category="update_failed", retryable=retryable)

    return complete_job(job, success=True)


def process_pending_jobs(limit: int = DEFAULT_BATCH_SIZE) -> dict[str, int]:
    logger.info("Starting activity job batch (limit=%d)", limit)
    jobs = claim_jobs(limit=limit)
    logger.info("Claimed %d activity job(s)", len(jobs))
    results = {
        "claimed": len(jobs),
        "completed": 0,
        "failed": 0,
        "retry_scheduled": 0,
    }

    for job in jobs:
        try:
            status = process_job(job)
        except Exception:
            logger.exception("Failed processing activity job %s", job.id)
            status = complete_job(job, success=False, failure_category="worker_error", retryable=True)
        logger.info("Activity job %s finished with status %s", job.id, status)
        if status in results:
            results[status] += 1

    logger.info(
        "Finished activity job batch (claimed=%d, completed=%d, failed=%d, retry_scheduled=%d)",
        results["claimed"],
        results["completed"],
        results["failed"],
        results["retry_scheduled"],
    )
    return results


def main() -> None:
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logger.setLevel(log_level)
    print(json.dumps(process_pending_jobs(), sort_keys=True))


if __name__ == "__main__":
    main()
