from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from remote_hunter.adapters.ashby import AshbyPublicAdapter
from remote_hunter.adapters.greenhouse import GreenhouseAdapter
from remote_hunter.adapters.lever import LeverAdapter
from remote_hunter.adapters.remotive import RemotiveAdapter
from remote_hunter.cli import main as cli_main
from remote_hunter.cli import process_jobs
from remote_hunter.dedupe import dedupe_jobs
from remote_hunter.models import CandidateProfile, Job
from remote_hunter.policy.guard import PolicyGuard
from remote_hunter.report import write_html
from remote_hunter.scoring.matcher import score_job
from remote_hunter.storage.db import Database
from remote_hunter.verification import verify_job


def _make_job(**kw) -> Job:
    base = dict(
        source="greenhouse",
        source_job_id="101",
        company="Acme",
        title="Senior Backend Engineer",
        url="https://example.com/jobs/101",
        remote=True,
        location_text="Worldwide Remote",
        description="Workplace type: Remote. Build Python, FastAPI, AWS, PostgreSQL microservices.",
        discovered_at=datetime.now(timezone.utc),
        verification_status="needs_review",
    )
    base.update(kw)
    return Job(**base)


def test_dedupe_handles_none_and_mixed_timestamps():
    now = datetime.now(timezone.utc)
    a = _make_job(source_job_id="50", verification_status="verified", posted_at=None, updated_at=None)
    b = _make_job(source_job_id="50", verification_status="verified", posted_at=now, updated_at=None)
    c = _make_job(source_job_id="50", verification_status="verified", posted_at=datetime(2025, 1, 1), updated_at=None)
    out = dedupe_jobs([a, b, c])
    assert len(out) == 1
    assert out[0].posted_at == now


def test_verification_ignores_negated_onsite_phrases():
    j = _make_job(
        description="100% remote position. Unlike on-site roles or hybrid teams, you work from anywhere."
    )
    verified = verify_job(j)
    assert verified.verification_status == "verified"
    assert verified.remote is True


def test_matcher_word_boundaries_gaps_freshness_and_thresholds():
    now = datetime.now(timezone.utc)
    profile = CandidateProfile(
        total_years=6,
        target_roles=["Backend Engineer"],
        skills={"languages": ["Python", "JavaScript"], "apis": ["REST APIs", "OpenAI APIs"]},
        remote_only=True,
    )
    # Contains "json" and "objects" (should NOT trigger "js") plus "kubernetes" (should appear in gaps)
    fresh_job = _make_job(
        title="Senior Backend Engineer",
        description="Work with JSON payloads, Python REST APIs, OpenAI APIs, and Kubernetes.",
        posted_at=now - timedelta(hours=4),
        verification_status="verified",
    )
    stale_job = fresh_job.model_copy(update={"posted_at": now - timedelta(days=20)})

    r_fresh = score_job(profile, fresh_job, now=now)
    r_stale = score_job(profile, stale_job, now=now)

    assert "javascript" not in " ".join(r_fresh.reasons).lower()
    assert "rest apis" in " ".join(r_fresh.reasons).lower()
    assert "openai apis" in " ".join(r_fresh.reasons).lower()
    assert "kubernetes" in r_fresh.gaps
    assert r_fresh.score > r_stale.score

    strict = score_job(
        profile,
        fresh_job,
        search_cfg={"minimum_match_score": 0.95, "high_priority_match_score": 0.98, "strong_match_score": 0.99},
        now=now,
    )
    assert strict.priority == "low"


def test_policy_guard_enforces_default_deny():
    guard = PolicyGuard(
        {
            "default": {"discovery": "manual_only", "automated_submission": "forbidden"},
            "sources": {
                "greenhouse": {"discovery": "allowed_public_get", "automated_submission": "forbidden"},
                "linkedin": {"discovery": "user_provided_material_only", "automated_submission": "forbidden"},
            },
        }
    )
    assert guard.decide("greenhouse", "discover").allowed is True
    assert guard.decide("greenhouse", "submit").allowed is False
    assert guard.decide("linkedin", "discover").allowed is False
    assert guard.decide("unknown_site", "discover").allowed is False


def test_database_and_multi_board_aggregation(tmp_path: Path):
    db_path = tmp_path / "hunter.sqlite3"
    settings = {
        "storage": {"sqlite_path": str(db_path)},
        "search": {"minimum_match_score": 0.45, "high_priority_match_score": 0.80, "strong_match_score": 0.90},
        "report": {
            "csv_path": str(tmp_path / "latest.csv"),
            "html_path": str(tmp_path / "latest.html"),
            "json_path": str(tmp_path / "latest.json"),
            "top_n": 50,
        },
    }
    profile = CandidateProfile(
        total_years=6,
        target_roles=["Backend Engineer"],
        skills={"languages": ["Python"], "cloud": ["AWS"]},
        remote_only=True,
    )
    j1 = _make_job(source="greenhouse", source_job_id="1", company="Alpha")
    j2 = _make_job(source="ashby", source_job_id="2", company="Beta", url="https://example.com/jobs/2")

    process_jobs(profile, [j1], settings, run_label="run1")
    _, pairs = process_jobs(profile, [j2], settings, run_label="run2")

    assert len(pairs) == 2
    with Database(str(db_path)) as db:
        assert len(db.list_jobs()) == 2
        assert len(db.list_events()) >= 2

    html_content = Path(settings["report"]["html_path"]).read_text(encoding="utf-8")
    assert 'id="prio-pills"' in html_content
    assert 'data-source="greenhouse"' in html_content
    assert 'data-source="ashby"' in html_content


def test_adapters_with_mock_transport_and_missing_url_guard():
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "greenhouse" in url:
            return httpx.Response(
                200,
                json={
                    "jobs": [
                        {"id": 1, "title": "Staff Python Engineer", "company_name": "GHCo", "absolute_url": "https://boards.greenhouse.io/ghco/jobs/1", "location": {"name": "Remote - Global"}, "content": "100% remote Python"},
                        {"id": 2, "title": "Broken No URL", "company_name": "GHCo"},
                    ]
                },
            )
        if "ashbyhq" in url:
            return httpx.Response(
                200,
                json={
                    "jobs": [
                        {"id": "a1", "title": "Backend Engineer", "companyName": "AshCo", "jobUrl": "https://jobs.ashbyhq.com/ashco/a1", "workplaceType": "Remote", "location": "Remote"},
                        {"id": "a2", "title": "Missing URL Entry"},
                    ]
                },
            )
        if "lever.co" in url:
            return httpx.Response(
                200,
                json=[
                    {"id": "l1", "text": "Platform Engineer", "hostedUrl": "https://jobs.lever.co/levco/l1", "workplaceType": "remote", "categories": {"location": "Remote", "commitment": "full_time"}, "createdAt": 1735000000000},
                ],
            )
        if "remotive.com" in url:
            return httpx.Response(
                200,
                json={
                    "jobs": [
                        {"id": 99, "title": "Senior FastAPI Dev", "company_name": "RemCo", "url": "https://remotive.com/remote-jobs/99", "candidate_required_location": "Worldwide", "tags": ["Python", "FastAPI"]},
                    ]
                },
            )
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        gh_jobs = GreenhouseAdapter("ghco", client=client).list_jobs()
        ab_jobs = AshbyPublicAdapter("ashco", client=client).list_jobs()
        lv_jobs = LeverAdapter("levco", client=client).list_jobs()
        rm_jobs = RemotiveAdapter(client=client).list_jobs()

    assert len(gh_jobs) == 1 and gh_jobs[0].remote is True
    assert len(ab_jobs) == 1 and ab_jobs[0].source == "ashby"
    assert len(lv_jobs) == 1 and lv_jobs[0].source == "lever" and lv_jobs[0].posted_at is not None
    assert len(rm_jobs) == 1 and rm_jobs[0].source == "remotive" and "Python" in rm_jobs[0].skills


def test_cli_validate_draft(tmp_path: Path):
    safe = tmp_path / "safe.txt"
    safe.write_text("I built distributed Python and FastAPI microservices on AWS.", encoding="utf-8")
    unsafe = tmp_path / "unsafe.txt"
    unsafe.write_text("I hold a security clearance and am authorized to work in the US.", encoding="utf-8")

    assert cli_main(["validate-draft", str(safe)]) == 0
    assert cli_main(["validate-draft", str(unsafe)]) == 2


def test_write_html_standalone(tmp_path: Path):
    out = tmp_path / "report.html"
    job = _make_job(verification_status="verified")
    match = score_job(CandidateProfile(total_years=6, target_roles=["Backend Engineer"], skills={"languages": ["Python"]}), job)
    write_html([(job, match)], str(out))
    text = out.read_text(encoding="utf-8")
    assert 'id="q"' in text and "Senior Backend Engineer" in text
