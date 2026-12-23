from __future__ import annotations
import csv, json
from pathlib import Path
from html import escape
from typing import Iterable
from .models import Job, MatchResult

def _rows(rows):
    return sorted(list(rows), key=lambda x:x[1].score, reverse=True)

def write_csv(rows:Iterable[tuple[Job,MatchResult]], path:str)->None:
    rows=_rows(rows); Path(path).parent.mkdir(parents=True,exist_ok=True)
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(["priority","score","company","title","remote","remote_evidence","location","employment_type","salary","posted_at","source","job_url","application_url","verification_status","reason","gaps"])
        for job,m in rows:
            w.writerow([m.priority,m.score,job.company,job.title,job.remote,"; ".join(job.remote_evidence),job.location_text,job.employment_type or "",job.salary_text or "",job.posted_at.isoformat() if job.posted_at else "",job.source,str(job.url),str(job.application_url or job.url),job.verification_status,"; ".join(m.reasons),"; ".join(m.gaps)])

def write_json(rows:Iterable[tuple[Job,MatchResult]], path:str)->None:
    rows=_rows(rows); Path(path).parent.mkdir(parents=True,exist_ok=True)
    payload=[]
    for job,m in rows:
        payload.append({"job":job.model_dump(mode="json"),"match":m.model_dump(mode="json")})
    Path(path).write_text(json.dumps(payload,indent=2),encoding='utf-8')

def write_html(rows:Iterable[tuple[Job,MatchResult]], path:str)->None:
    rows=_rows(rows); Path(path).parent.mkdir(parents=True,exist_ok=True)
    cards=[]
    for job,m in rows:
        apply_url=str(job.application_url or job.url)
        cards.append(f"""<article class='card'><div class='top'><span>{escape(m.priority.upper())}</span><strong>{m.score:.0%}</strong></div><h2>{escape(job.title)}</h2><h3>{escape(job.company)}</h3><p><b>Remote:</b> {escape(str(job.remote))} &nbsp; <b>Location:</b> {escape(job.location_text)}</p><p><b>Verification:</b> {escape(job.verification_status)} &nbsp; <b>Source:</b> {escape(job.source)}</p><p>{escape('; '.join(m.reasons) or 'Matched candidate profile')}</p>{('<p><b>Gaps:</b> '+escape(', '.join(m.gaps))+'</p>') if m.gaps else ''}<p><b>Remote evidence:</b> {escape('; '.join(job.remote_evidence) or 'None')}</p><a href='{escape(apply_url,quote=True)}' target='_blank' rel='noopener'>Open application / job page →</a></article>""")
    html=f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Remote Hunter</title><style>body{{font-family:system-ui;margin:24px;max-width:1200px}}.card{{border:1px solid #ddd;border-radius:14px;padding:18px;margin:14px 0}}.top{{display:flex;justify-content:space-between}}a{{text-decoration:none}}h2{{margin-bottom:4px}}h3{{margin-top:0}}small{{color:#666}}</style></head><body><h1>Remote Hunter — Candidate Job Report</h1><p><small>Remote-only, technology-only, evidence-backed.</small></p>{''.join(cards)}</body></html>"
    Path(path).write_text(html,encoding='utf-8')
