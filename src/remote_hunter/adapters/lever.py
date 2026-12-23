from __future__ import annotations

from datetime import datetime, timezone

import httpx

from ..models import Job


class LeverAdapter:
    """Public GET-only discovery for a Lever job postings site.

    Endpoint: https://api.lever.co/v0/postings/{company}?mode=json
    """

    def __init__(self, company_slug: str, client: httpx.Client | None = None):
        self.company_slug = company_slug
        self._owns_client = client is None
        self.client = client or httpx.Client(timeout=20)

    def __enter__(self) -> LeverAdapter:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client and self.client is not None:
            self.client.close()

    def list_jobs(self) -> list[Job]:
        endpoint = f"https://api.lever.co/v0/postings/{self.company_slug}?mode=json"
        response = self.client.get(endpoint)
        response.raise_for_status()
        postings = response.json()
        if not isinstance(postings, list):
            return []
        now = datetime.now(timezone.utc)
        out: list[Job] = []
        for raw in postings:
            if not isinstance(raw, dict):
                continue
            job_url = raw.get("hostedUrl") or raw.get("applyUrl")
            apply_url = raw.get("applyUrl") or job_url
            if not job_url:
                continue
            cats = raw.get("categories") or {}
            location = cats.get("location") or ""
            commitment = cats.get("commitment") or None
            workplace = (raw.get("workplaceType") or "").lower()
            desc = raw.get("descriptionPlain") or raw.get("description") or ""
            remote = workplace == "remote" or "remote" in location.lower()
            evidence = [f"workplaceType={workplace}"] if workplace == "remote" else []
            out.append(
                Job(
                    source="lever",
                    source_job_id=str(raw.get("id") or job_url),
                    company=self.company_slug,
                    title=raw.get("text") or "",
                    url=job_url,
                    application_url=apply_url,
                    location_text=location,
                    remote=remote,
                    remote_evidence=evidence,
                    employment_type=commitment,
                    description=desc,
                    posted_at=_parse_epoch_ms(raw.get("createdAt")),
                    discovered_at=now,
                )
            )
        return out


def _parse_epoch_ms(value) -> datetime | None:
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(float(value) / 1000.0, tz=timezone.utc)
    except (ValueError, TypeError, OSError):
        return None
