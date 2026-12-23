from __future__ import annotations
import re
from urllib.parse import urlparse
from .models import Job

def _norm(s: str) -> str:
    s=re.sub(r"[^a-z0-9]+"," ",s.lower()).strip()
    return re.sub(r"\s+"," ",s)

def canonical_key(job: Job) -> str:
    stable = job.source_job_id.strip()
    if stable and stable.lower() not in {"none", "null"}:
        return f"id:{_norm(job.company)}:{_norm(job.title)}:{stable}"
    host=urlparse(str(job.url)).netloc
    return f"fuzzy:{_norm(job.company)}:{_norm(job.title)}:{_norm(job.location_text)}:{host}"

def dedupe_jobs(jobs: list[Job]) -> list[Job]:
    best: dict[str, Job]={}
    for job in jobs:
        key=canonical_key(job)
        if key not in best:
            best[key]=job
            continue
        old=best[key]
        # Prefer verified, then newer updates.
        rank={"verified":2,"needs_review":1,"rejected":0}
        old_rank=rank[old.verification_status]
        new_rank=rank[job.verification_status]
        if (new_rank, job.updated_at or job.posted_at) > (old_rank, old.updated_at or old.posted_at):
            best[key]=job
    return list(best.values())
