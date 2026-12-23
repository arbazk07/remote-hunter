from __future__ import annotations

import re
from datetime import datetime, timezone

from ..models import CandidateProfile, Job, MatchResult

TERM_ALIASES: dict[str, set[str]] = {
    "python": {"python"},
    "javascript": {"javascript", "js"},
    "typescript": {"typescript", "ts"},
    "java": {"java"},
    "django": {"django"},
    "flask": {"flask"},
    "fastapi": {"fastapi"},
    "react": {"react", "react.js", "reactjs"},
    "postgresql": {"postgresql", "postgres"},
    "mongodb": {"mongodb", "mongo"},
    "redis": {"redis"},
    "dynamodb": {"dynamodb"},
    "mysql": {"mysql"},
    "sqlite": {"sqlite"},
    "aws": {"aws", "amazon web services"},
    "aws lambda": {"lambda", "aws lambda"},
    "docker": {"docker"},
    "github actions": {"github actions"},
    "kubernetes": {"kubernetes", "k8s"},
    "microservices": {"microservices", "microservice"},
    "rest apis": {"rest api", "rest apis", "restful api", "restful apis"},
    "websockets": {"websocket", "websockets"},
    "pytorch": {"pytorch"},
    "scikit-learn": {"scikit learn", "scikit-learn", "sklearn"},
    "hugging face": {"hugging face", "transformers"},
    "openai apis": {"openai", "openai api", "openai apis", "chatgpt api"},
    "opencv": {"opencv"},
    "pandas": {"pandas"},
    "numpy": {"numpy"},
    "cloudformation": {"cloudformation"},
    "aws cdk": {"aws cdk", "cdk"},
    "selenium": {"selenium"},
    "playwright": {"playwright"},
    "system design": {"system design", "distributed systems"},
    "ci/cd": {"ci/cd", "continuous integration", "continuous delivery"},
}

CLOUD_SYSTEM_TERMS = {
    "aws",
    "aws lambda",
    "docker",
    "kubernetes",
    "microservices",
    "system design",
    "cloudformation",
    "aws cdk",
    "ci/cd",
    "redis",
    "postgresql",
}

ROLE_FAMILIES = {
    "backend": ["backend", "python", "django", "flask", "fastapi", "api engineer", "microservices"],
    "fullstack": ["full stack", "fullstack", "software engineer", "web application"],
    "cloud": ["cloud", "aws", "platform", "infrastructure"],
    "ai": ["ai engineer", "ml engineer", "machine learning", "applied ai"],
    "data": ["data engineer", "data platform"],
    "leadership": ["lead", "staff", "architect", "principal"],
}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("-", " ")).strip()


def _contains_term(norm_text: str, needle: str) -> bool:
    norm_needle = _norm(needle)
    if not norm_needle:
        return False
    pattern = rf"(?<![a-z0-9]){re.escape(norm_needle)}(?![a-z0-9])"
    return bool(re.search(pattern, norm_text))


def _has_any(norm_text: str, needles: set[str] | list[str]) -> bool:
    return any(_contains_term(norm_text, n) for n in needles)


def _profile_terms(profile: CandidateProfile) -> set[str]:
    out: set[str] = set()
    for values in profile.skills.values():
        out.update(_norm(v) for v in values)
    return out


def _analyze_skills(profile_terms: set[str], norm_job_text: str) -> tuple[list[str], list[str]]:
    """Return (matched_skills, missing_job_skills_gaps)."""
    matched: list[str] = []
    gaps: list[str] = []
    for canonical, aliases in TERM_ALIASES.items():
        if not _has_any(norm_job_text, aliases | {canonical}):
            continue
        candidate_has = canonical in profile_terms or any(_norm(a) in profile_terms for a in aliases)
        if candidate_has:
            matched.append(canonical)
        else:
            gaps.append(canonical)
    return matched, gaps


def _freshness_score(job: Job, lookback_hours: float, now: datetime | None = None) -> float:
    ts = job.posted_at or job.updated_at
    if ts is None:
        return 0.75
    now = now or datetime.now(timezone.utc)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    age_hours = max(0.0, (now - ts.astimezone(timezone.utc)).total_seconds() / 3600.0)
    if age_hours <= 24.0:
        return 1.0
    if age_hours <= lookback_hours:
        ratio = (age_hours - 24.0) / max(1.0, lookback_hours - 24.0)
        return round(1.0 - 0.4 * ratio, 4)
    return 0.35


def score_job(
    profile: CandidateProfile,
    job: Job,
    search_cfg: dict | None = None,
    now: datetime | None = None,
) -> MatchResult:
    cfg = search_cfg or {}
    min_score = float(cfg.get("minimum_match_score", 0.52))
    high_score = float(cfg.get("high_priority_match_score", 0.80))
    strong_score = float(cfg.get("strong_match_score", 0.90))
    lookback_hours = float(cfg.get("lookback_hours", 168))

    key = f"{job.source}:{job.source_job_id}"
    title = _norm(job.title)
    text = _norm(f"{job.title} {job.description} {' '.join(job.skills)}")
    reasons: list[str] = []

    if profile.remote_only and (not job.remote or job.verification_status == "rejected"):
        return MatchResult(job_key=key, score=0.0, priority="reject", hard_reject_reason="Not confirmed remote")
    if any(_contains_term(title, x) for x in profile.excluded_roles):
        return MatchResult(job_key=key, score=0.0, priority="reject", hard_reject_reason="Excluded role")
    if any(_contains_term(title, x) for x in ("intern", "junior", "trainee")):
        return MatchResult(job_key=key, score=0.0, priority="reject", hard_reject_reason="Under-level role")

    target_hits = sum(1 for r in profile.target_roles if _contains_term(title, r))
    title_component = min(target_hits / 2.0, 1.0) if target_hits else 0.0

    pterms = _profile_terms(profile)
    matched, gaps = _analyze_skills(pterms, text)
    denom = max(3, min(8, len(pterms) or 3))
    skill_component = min(len(matched) / denom, 1.0)

    cloud_hits = [s for s in matched if s in CLOUD_SYSTEM_TERMS]
    cloud_component = min(len(cloud_hits) / 3.0, 1.0)

    exp_component = 1.0 if profile.total_years >= 5 else 0.7
    senior_component = 1.0 if any(_contains_term(title, k) for k in ("senior", "staff", "lead", "principal", "architect")) else 0.75
    role_component = max(
        title_component,
        max(
            (sum(1 for k in keys if _contains_term(title, k)) / len(keys) for keys in ROLE_FAMILIES.values()),
            default=0.0,
        ),
    )
    remote_component = 1.0 if job.remote and job.verification_status == "verified" else 0.65
    fresh_component = _freshness_score(job, lookback_hours, now=now)
    emp_component = 1.0 if (not job.employment_type or job.employment_type in profile.employment_types) else 0.6

    if matched:
        reasons.append("Skill evidence: " + ", ".join(matched[:10]))
    if cloud_hits:
        reasons.append("Cloud/system design evidence: " + ", ".join(cloud_hits[:5]))
    if any(_contains_term(title, k) for k in ("senior", "staff", "lead", "principal")):
        reasons.append("Seniority aligns with candidate experience")
    if job.verification_status == "verified":
        reasons.append("Remote status independently verified")

    score = (
        0.25 * role_component
        + 0.30 * skill_component
        + 0.15 * exp_component * senior_component
        + 0.10 * cloud_component
        + 0.10 * remote_component
        + 0.05 * fresh_component
        + 0.05 * emp_component
    )
    score = round(max(0.0, min(score, 1.0)), 4)

    if score >= strong_score:
        priority = "exceptional"
    elif score >= high_score:
        priority = "high"
    elif score >= min_score:
        priority = "medium"
    else:
        priority = "low"

    return MatchResult(job_key=key, score=score, priority=priority, reasons=reasons, gaps=gaps)
