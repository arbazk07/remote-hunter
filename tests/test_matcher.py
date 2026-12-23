from datetime import datetime, timezone

from remote_hunter.models import CandidateProfile, Job
from remote_hunter.scoring.matcher import score_job


def test_remote_good_match():
    p = CandidateProfile(total_years=7, target_roles=["Backend Engineer"], skills={"languages": ["python"], "cloud": ["aws"]}, remote_only=True)
    j = Job(source="test", source_job_id="1", company="Acme", title="Senior Backend Engineer", url="https://example.com/jobs/1", remote=True, description="Python AWS backend", discovered_at=datetime.now(timezone.utc))
    r = score_job(p, j)
    assert r.priority in {"high", "medium"}
    assert r.score > 0

def test_non_remote_rejected():
    p = CandidateProfile(remote_only=True)
    j = Job(source="test", source_job_id="2", company="Acme", title="Engineer", url="https://example.com/jobs/2", remote=False, discovered_at=datetime.now(timezone.utc))
    r = score_job(p, j)
    assert r.priority == "reject"
