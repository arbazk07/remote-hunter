from __future__ import annotations

from datetime import datetime, timezone

import httpx

from ..models import Job


class GreenhouseAdapter:
    """Public GET-only discovery for a Greenhouse job board.

    This adapter does not submit candidate applications.
    """

    def __init__(self, board_token: str, client: httpx.Client | None = None):
        self.board_token = board_token
        self._owns_client = client is None
        self.client = client or httpx.Client(timeout=20)

    def __enter__(self) -> GreenhouseAdapter:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client and self.client is not None:
            self.client.close()

    def list_jobs(self) -> list[Job]:
        endpoint = f"https://boards-api.greenhouse.io/v1/boards/{self.board_token}/jobs?content=true"
        response = self.client.get(endpoint)
        response.raise_for_status()
        data = response.json()
        now = datetime.now(timezone.utc)
        out: list[Job] = []
        for raw in data.get("jobs", []):
            job_url = raw.get("absolute_url")
            if not job_url:
                continue
            location = (raw.get("location") or {}).get("name", "")
            offices = " ".join(str(o.get("location", "")) for o in (raw.get("offices") or []))
            desc = raw.get("content") or ""
            combined = f"{location} {offices} {desc}".lower()
            explicit_remote = any(
                p in combined
                for p in ("workplace type: remote", "remote -", "fully remote", "100% remote", "work from anywhere")
            )
            out.append(
                Job(
                    source="greenhouse",
                    source_job_id=str(raw.get("id") or job_url),
                    company=raw.get("company_name") or self.board_token,
                    title=raw.get("title") or "",
                    url=job_url,
                    application_url=job_url,
                    location_text=location,
                    remote=explicit_remote,
                    remote_evidence=["Explicit remote wording found in public board content"] if explicit_remote else [],
                    description=desc,
                    posted_at=_parse_dt(raw.get("first_published")),
                    updated_at=_parse_dt(raw.get("updated_at")),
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
