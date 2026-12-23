from __future__ import annotations

from datetime import datetime, timezone

import httpx

from ..models import Job


class AshbyPublicAdapter:
    """Reads Ashby's documented public job-board API.

    Endpoint: https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}?includeCompensation=true
    """

    def __init__(self, job_board_name: str, client: httpx.Client | None = None):
        self.job_board_name = job_board_name
        self._owns_client = client is None
        self.client = client or httpx.Client(timeout=20)

    def __enter__(self) -> AshbyPublicAdapter:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client and self.client is not None:
            self.client.close()

    def list_jobs(self) -> list[Job]:
        url = f"https://api.ashbyhq.com/posting-api/job-board/{self.job_board_name}?includeCompensation=true"
        r = self.client.get(url)
        r.raise_for_status()
        data = r.json()
        now = datetime.now(timezone.utc)
        out: list[Job] = []
        for raw in data.get("jobs", []):
            apply_url = raw.get("applyUrl") or raw.get("jobUrl")
            job_url = raw.get("jobUrl") or apply_url
            if not job_url:
                continue
            loc = raw.get("location") or ""
            secs = " ".join(
                (x.get("location") or "")
                for x in raw.get("secondaryLocations", [])
                if isinstance(x, dict)
            )
            workplace = (raw.get("workplaceType") or raw.get("workplace_type") or "").lower()
            desc = raw.get("descriptionHtml") or raw.get("description") or ""
            remote = workplace == "remote" or "remote" in f"{loc} {secs}".lower()
            out.append(
                Job(
                    source="ashby",
                    source_job_id=str(raw.get("id") or job_url),
                    company=raw.get("companyName") or raw.get("organizationName") or self.job_board_name,
                    title=raw.get("title") or "",
                    url=job_url,
                    application_url=apply_url,
                    location_text=" | ".join(x for x in (loc, secs) if x),
                    remote=remote,
                    remote_evidence=[f"workplaceType={workplace}"] if workplace else [],
                    employment_type=raw.get("employmentType"),
                    salary_text=_comp(raw.get("compensation")),
                    description=desc,
                    posted_at=_parse_dt(raw.get("publishedAt") or raw.get("published_at")),
                    updated_at=_parse_dt(raw.get("updatedAt") or raw.get("updated_at")),
                    discovered_at=now,
                )
            )
        return out


def _parse_dt(value) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _comp(value) -> str | None:
    if not value:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return str(value)
    return None
