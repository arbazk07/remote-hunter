from __future__ import annotations
from datetime import datetime, timezone
import re
import httpx
from ..models import Job

class GreenhouseAdapter:
    """Public GET-only discovery for a Greenhouse job board.

    This adapter does not submit candidate applications.
    """
    def __init__(self, board_token:str, client:httpx.Client|None=None):
        self.board_token=board_token
        self.client=client or httpx.Client(timeout=20)

    def list_jobs(self)->list[Job]:
        endpoint=f"https://boards-api.greenhouse.io/v1/boards/{self.board_token}/jobs?content=true"
        response=self.client.get(endpoint); response.raise_for_status(); data=response.json(); now=datetime.now(timezone.utc)
        out=[]
        for raw in data.get("jobs",[]):
            location=(raw.get("location") or {}).get("name","")
            offices=" ".join(str(o.get("location", "")) for o in (raw.get("offices") or []))
            desc=raw.get("content") or ""
            combined=f"{location} {offices} {desc}".lower()
            explicit_remote=any(p in combined for p in ("workplace type: remote","remote -","fully remote","100% remote","work from anywhere"))
            remote=explicit_remote and not any(p in combined for p in ("hybrid","on-site","onsite"))
            out.append(Job(source="greenhouse",source_job_id=str(raw.get("id")),company=raw.get("company_name") or "",title=raw.get("title") or "",url=raw.get("absolute_url"),application_url=raw.get("absolute_url"),location_text=location,remote=remote,remote_evidence=["Explicit remote wording found in public board content"] if remote else [],description=desc,posted_at=_parse_dt(raw.get("first_published")),updated_at=_parse_dt(raw.get("updated_at")),discovered_at=now))
        return out

def _parse_dt(value):
    if not value: return None
    try: return datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError: return None
