from __future__ import annotations

import re

from .models import Job

REMOTE_POSITIVE = [
    "workplace type: remote",
    "workplace type - remote",
    "remote -",
    "remote/",
    "remote first",
    "remote-first",
    "fully remote",
    "100% remote",
    "remote position",
    "remote role",
    "work from anywhere",
    "worldwide remote",
]

REMOTE_NEGATIVE_TERMS = (
    "on-site",
    "onsite",
    "hybrid",
    "in-office",
    "office-based",
    "must be in office",
)

_NEGATED_NEGATIVE_RE = re.compile(
    r"\b(?:not|no|never|unlike|without|non|zero|instead of|rather than)\s+"
    r"(?:an?\s+)?(?:on-site|onsite|hybrid|in-office|office-based)"
    r"(?:\s+(?:roles?|teams?|positions?|work|jobs?))?"
    r"(?:\s*(?:or|/|and|nor)\s+(?:an?\s+)?(?:on-site|onsite|hybrid|in-office|office-based))?\b",
    flags=re.IGNORECASE,
)

_NEGATIVE_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(term) for term in REMOTE_NEGATIVE_TERMS) + r")\b",
    flags=re.IGNORECASE,
)


def has_contradictory_onsite(text: str) -> bool:
    """Return True if text asserts an on-site/hybrid requirement (ignoring negated mentions)."""
    cleaned = _NEGATED_NEGATIVE_RE.sub(" ", text)
    return bool(_NEGATIVE_RE.search(cleaned))


def verify_job(job: Job) -> Job:
    text = f"{job.location_text} {job.description}".lower()
    notes: list[str] = []
    if not job.company or not job.title or not job.url:
        return job.model_copy(
            update={
                "verification_status": "rejected",
                "verification_notes": ["Missing core job identity fields"],
            }
        )
    explicit = any(p in text for p in REMOTE_POSITIVE) or bool(job.remote_evidence)
    contradictory = has_contradictory_onsite(text)
    if job.remote and explicit and not contradictory:
        notes.append("Explicit remote evidence found")
        evidence = list(dict.fromkeys([*job.remote_evidence, *notes]))
        return job.model_copy(
            update={
                "verification_status": "verified",
                "remote_evidence": evidence,
                "verification_notes": notes,
            }
        )
    if contradictory:
        return job.model_copy(
            update={
                "remote": False,
                "verification_status": "rejected",
                "verification_notes": ["Contradictory onsite/hybrid evidence"],
            }
        )
    notes.append("Remote status not explicit enough")
    return job.model_copy(
        update={
            "verification_status": "needs_review",
            "verification_notes": notes,
        }
    )
