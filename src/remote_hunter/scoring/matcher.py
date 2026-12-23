from __future__ import annotations
import re
from ..models import CandidateProfile, Job, MatchResult

TERM_ALIASES={
  "python": {"python"}, "javascript": {"javascript","js"}, "java":{"java"},
  "django":{"django"}, "flask":{"flask"}, "fastapi":{"fastapi"}, "react":{"react","react.js"},
  "postgresql":{"postgresql","postgres"}, "mongodb":{"mongodb","mongo"}, "redis":{"redis"},
  "dynamodb":{"dynamodb"}, "mysql":{"mysql"}, "sqlite":{"sqlite"},
  "aws":{"aws","amazon web services"}, "aws lambda":{"lambda","aws lambda"},
  "docker":{"docker"}, "github actions":{"github actions"}, "kubernetes":{"kubernetes","k8s"},
  "microservices":{"microservices","microservice"}, "rest APIs":{"rest api","restful api","apis"},
  "websockets":{"websocket","websockets"}, "pytorch":{"pytorch"}, "scikit-learn":{"scikit-learn","sklearn"},
  "hugging face":{"hugging face","transformers"}, "openai APIs":{"openai","chatgpt api"},
  "opencv":{"opencv"}, "pandas":{"pandas"}, "numpy":{"numpy"}, "cloudformation":{"cloudformation"},
  "aws cdk":{"aws cdk","cdk"}, "selenium":{"selenium"}, "playwright":{"playwright"},
  "system design":{"system design"}, "ci/cd":{"ci/cd","continuous integration","continuous delivery"},
}

ROLE_FAMILIES={
  "backend":["backend","python","django","flask","fastapi","api engineer","microservices"],
  "fullstack":["full stack","fullstack","software engineer","web application"],
  "cloud":["cloud","aws","platform","infrastructure"],
  "ai":["ai engineer","ml engineer","machine learning","applied ai"],
  "data":["data engineer","data platform"],
  "leadership":["lead","staff","architect","principal"],
}

def _norm(text:str)->str:
    return re.sub(r"\s+"," ",text.lower().replace("-"," "))

def _has_any(text:str, needles:set[str]|list[str])->bool:
    t=_norm(text)
    return any(n in t for n in needles)

def _profile_terms(profile:CandidateProfile)->set[str]:
    out=set()
    for values in profile.skills.values():
        out.update(_norm(v) for v in values)
    return out

def _matched_skill_count(profile_terms:set[str], job_text:str)->tuple[int,list[str]]:
    t=_norm(job_text)
    matched=[]
    for canonical, aliases in TERM_ALIASES.items():
        if canonical in profile_terms or any(a in profile_terms for a in aliases):
            if _has_any(t, aliases):
                matched.append(canonical)
    return len(matched), matched

def score_job(profile:CandidateProfile, job:Job)->MatchResult:
    key=f"{job.source}:{job.source_job_id}"
    title=_norm(job.title); text=_norm(f"{job.title} {job.description} {' '.join(job.skills)}")
    reasons=[]; gaps=[]
    if profile.remote_only and (not job.remote or job.verification_status=="rejected"):
        return MatchResult(job_key=key, score=0, priority="reject", hard_reject_reason="Not confirmed remote")
    if any(_norm(x) in title for x in profile.excluded_roles):
        return MatchResult(job_key=key, score=0, priority="reject", hard_reject_reason="Excluded role")
    if any(x in title for x in ("intern","junior","trainee")):
        return MatchResult(job_key=key, score=0, priority="reject", hard_reject_reason="Under-level role")

    target_hits=sum(1 for r in profile.target_roles if _norm(r) in title)
    title_component=min(target_hits/3,1.0) if target_hits else 0.0
    pterms=_profile_terms(profile)
    matched_count, matched=_matched_skill_count(pterms,text)
    skill_component=min(matched_count/max(3,min(8,len(pterms))),1.0)
    exp_component=1.0 if profile.total_years>=5 else 0.7
    senior_component=1.0 if any(k in title for k in ("senior","staff","lead","principal","architect")) else 0.75
    role_component=max(title_component, max((sum(k in title for k in keys)/len(keys) for keys in ROLE_FAMILIES.values()), default=0.0))
    remote_component=1.0 if job.remote and job.verification_status=="verified" else 0.65
    fresh_component=1.0

    if matched: reasons.append("Skill evidence: "+", ".join(matched[:10]))
    if any(k in title for k in ("senior","staff","lead","principal")):
        reasons.append("Seniority aligns with 5+ years experience")
    if job.verification_status=="verified": reasons.append("Remote status independently verified")

    score=(0.25*role_component+0.30*skill_component+0.15*exp_component*senior_component+0.10*skill_component+0.10*remote_component+0.05*fresh_component+0.05*(1.0 if job.employment_type in profile.employment_types else 0.6))
    score=round(max(0,min(score,1)),4)
    if score>=0.90: priority="exceptional"
    elif score>=0.80: priority="high"
    elif score>=0.62: priority="medium"
    else: priority="low"
    return MatchResult(job_key=key,score=score,priority=priority,reasons=reasons,gaps=gaps)
