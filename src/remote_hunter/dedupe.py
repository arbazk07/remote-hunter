from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urlparse

from .models import Job

_MIN_UTC = datetime.min.replace(tzinfo=timezone.utc)


def _norm(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()
    return re.sub(r"\s+", " ", s)


def _sort_timestamp(job: Job) -> datetime:
    dt = job.updated_at or job.posted_at
    if dt is None:
        return _MIN_UTC
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def canonical_key(job: Job) -> str:
    stable = job.source_job_id.strip()
    if stable and stable.lower() not in {"none", "null"}:
        return f"id:{_norm(job.company)}:{_norm(job.title)}:{stable}"
    host = urlparse(str(job.url)).netloc
    return f"fuzzy:{_norm(job.company)}:{_norm(job.title)}:{_norm(job.location_text)}:{host}"


def dedupe_jobs(jobs: list[Job]) -> list[Job]:
    best: dict[str, Job] = {}
    rank = {"verified": 2, "needs_review": 1, "rejected": 0}
    for job in jobs:
        key = canonical_key(job)
        if key not in best:
            best[key] = job
            continue
        old = best[key]
        old_rank = rank[old.verification_status]
        new_rank = rank[job.verification_status]
        if (new_rank, _sort_timestamp(job)) > (old_rank, _sort_timestamp(old)):
            best[key] = job
    return list(best.values())
