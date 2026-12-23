from datetime import datetime, timezone

from remote_hunter.dedupe import dedupe_jobs
from remote_hunter.models import CandidateProfile, Job
from remote_hunter.scoring.matcher import score_job
from remote_hunter.verification import verify_job


def job(**kw):
    base = dict(
        source="test",
        source_job_id="1",
        company="Acme",
        title="Senior Backend Engineer",
        url="https://example.com/jobs/1",
        remote=True,
        location_text="Remote",
        description="Python FastAPI AWS PostgreSQL microservices",
        discovered_at=datetime.now(timezone.utc),
        verification_status="needs_review",
    )
    base.update(kw)
    return Job(**base)


def test_remote_verification():
    j = verify_job(job(description="Workplace type: Remote. Python FastAPI AWS"))
    assert j.verification_status == "verified"


def test_hybrid_rejected():
    j = verify_job(job(description="Hybrid role, remote some days. Python"))
    assert j.verification_status == "rejected"


def test_dedupe_stable_id():
    a = job(source_job_id="99")
    b = job(source_job_id="99", source="another")
    out = dedupe_jobs([a, b])
    assert len(out) == 1


def test_match():
    p = CandidateProfile(
        total_years=5.5,
        target_roles=["Backend Engineer"],
        skills={
            "languages": ["Python"],
            "backend_frameworks": ["FastAPI"],
            "cloud": ["AWS"],
            "databases": ["PostgreSQL"],
        },
        remote_only=True,
    )
    j = verify_job(
        job(description="Workplace type: Remote. Python FastAPI AWS PostgreSQL microservices", remote=True)
    )
    r = score_job(p, j)
    assert r.score > 0.5 and r.priority != "reject"
