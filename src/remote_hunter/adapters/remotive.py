from __future__ import annotations

from datetime import datetime, timezone

import httpx

from ..models import Job


class RemotiveAdapter:
    """Public GET-only discovery for Remotive's documented public remote-jobs API.

    Endpoint: https://remotive.com/api/remote-jobs
    """

    def __init__(
        self,
        category: str | None = "software-dev",
        search: str | None = None,
        client: httpx.Client | None = None,
    ):
        self.category = category
        self.search = search
        self._owns_client = client is None
        self.client = client or httpx.Client(timeout=20)

    def __enter__(self) -> RemotiveAdapter:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client and self.client is not None:
            self.client.close()

    def list_jobs(self) -> list[Job]:
        params: dict[str, str] = {}
        if self.category:
            params["category"] = self.category
        if self.search:
            params["search"] = self.search
        response = self.client.get("https://remotive.com/api/remote-jobs", params=params)
        response.raise_for_status()
        data = response.json()
        now = datetime.now(timezone.utc)
        out: list[Job] = []
        for raw in data.get("jobs", []):
            if not isinstance(raw, dict):
                continue
            job_url = raw.get("url")
            if not job_url:
                continue
            location = raw.get("candidate_required_location") or "Worldwide Remote"
            tags = [str(t) for t in (raw.get("tags") or []) if t]
            out.append(
                Job(
                    source="remotive",
                    source_job_id=str(raw.get("id") or job_url),
                    company=raw.get("company_name") or "",
                    title=raw.get("title") or "",
                    url=job_url,
                    application_url=job_url,
                    location_text=location,
                    remote=True,
                    remote_evidence=["Listed on Remotive remote-only public API"],
                    employment_type=raw.get("job_type"),
                    salary_text=raw.get("salary") or None,
                    description=raw.get("description") or "",
                    skills=tags,
                    posted_at=_parse_dt(raw.get("publication_date")),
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
