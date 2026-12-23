from __future__ import annotations
import re
from .models import Job

REMOTE_POSITIVE = [
    "workplace type: remote", "workplace type - remote", "remote -", "remote/", "remote first",
    "fully remote", "100% remote", "remote position", "remote role", "work from anywhere",
]
REMOTE_NEGATIVE = ["on-site", "onsite", "hybrid", "in-office", "office-based", "must be in office"]

def verify_job(job: Job) -> Job:
    text = f"{job.location_text} {job.description}".lower()
    notes=[]
    if not job.company or not job.title or not job.url:
        return job.model_copy(update={"verification_status":"rejected", "verification_notes":["Missing core job identity fields"]})
    explicit = any(p in text for p in REMOTE_POSITIVE)
    contradictory = any(p in text for p in REMOTE_NEGATIVE)
    if job.remote and explicit and not contradictory:
        notes.append("Explicit remote evidence found")
        return job.model_copy(update={"verification_status":"verified", "remote_evidence":notes, "verification_notes":notes})
    if contradictory:
        return job.model_copy(update={"remote":False, "verification_status":"rejected", "verification_notes":["Contradictory onsite/hybrid evidence"]})
    notes.append("Remote status not explicit enough")
    return job.model_copy(update={"verification_status":"needs_review", "verification_notes":notes})
