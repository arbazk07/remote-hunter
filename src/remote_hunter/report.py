from __future__ import annotations

import csv
from html import escape
import json
from pathlib import Path
from typing import Iterable

from .models import Job, MatchResult


def _rows(rows: Iterable[tuple[Job, MatchResult]]) -> list[tuple[Job, MatchResult]]:
    return sorted(list(rows), key=lambda x: x[1].score, reverse=True)


def write_csv(rows: Iterable[tuple[Job, MatchResult]], path: str) -> None:
    ordered = _rows(rows)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "priority",
                "score",
                "company",
                "title",
                "remote",
                "remote_evidence",
                "location",
                "employment_type",
                "salary",
                "posted_at",
                "source",
                "job_url",
                "application_url",
                "verification_status",
                "reason",
                "gaps",
            ]
        )
        for job, m in ordered:
            w.writerow(
                [
                    m.priority,
                    m.score,
                    job.company,
                    job.title,
                    job.remote,
                    "; ".join(job.remote_evidence),
                    job.location_text,
                    job.employment_type or "",
                    job.salary_text or "",
                    job.posted_at.isoformat() if job.posted_at else "",
                    job.source,
                    str(job.url),
                    str(job.application_url or job.url),
                    job.verification_status,
                    "; ".join(m.reasons),
                    "; ".join(m.gaps),
                ]
            )


def write_json(rows: Iterable[tuple[Job, MatchResult]], path: str) -> None:
    ordered = _rows(rows)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    payload = [
        {"job": job.model_dump(mode="json"), "match": m.model_dump(mode="json")}
        for job, m in ordered
    ]
    Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def write_html(rows: Iterable[tuple[Job, MatchResult]], path: str) -> None:
    ordered = _rows(rows)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sources = sorted({job.source for job, _ in ordered})
    source_options = "".join(
        f"<option value='{escape(s, quote=True)}'>{escape(s)}</option>" for s in sources
    )

    cards = []
    for job, m in ordered:
        apply_url = str(job.application_url or job.url)
        search_blob = f"{job.title} {job.company} {job.location_text} {' '.join(m.reasons)} {' '.join(m.gaps)}".lower()
        gaps_html = f"<p><b>Gaps:</b> {escape(', '.join(m.gaps))}</p>" if m.gaps else ""
        cards.append(
            f"<article class='card' data-priority='{escape(m.priority, quote=True)}' "
            f"data-source='{escape(job.source, quote=True)}' "
            f"data-search='{escape(search_blob, quote=True)}'>"
            f"<div class='top'><span class='badge badge-{escape(m.priority, quote=True)}'>{escape(m.priority.upper())}</span>"
            f"<strong>{m.score:.0%}</strong></div>"
            f"<h2>{escape(job.title)}</h2>"
            f"<h3>{escape(job.company)}</h3>"
            f"<p><b>Remote:</b> {escape(str(job.remote))} &nbsp; <b>Location:</b> {escape(job.location_text)}</p>"
            f"<p><b>Verification:</b> {escape(job.verification_status)} &nbsp; <b>Source:</b> {escape(job.source)}</p>"
            f"<p>{escape('; '.join(m.reasons) or 'Matched candidate profile')}</p>"
            f"{gaps_html}"
            f"<p><b>Remote evidence:</b> {escape('; '.join(job.remote_evidence) or 'None')}</p>"
            f"<a href='{escape(apply_url, quote=True)}' target='_blank' rel='noopener noreferrer'>Open application / job page →</a>"
            f"</article>"
        )

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Remote Hunter — Candidate Job Report</title>
<style>
body{{font-family:system-ui,-apple-system,sans-serif;margin:24px auto;max-width:1100px;padding:0 16px;color:#111;background:#fafafa}}
.controls{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:16px 0;padding:12px;background:#fff;border:1px solid #e5e7eb;border-radius:12px}}
.controls input,.controls select{{padding:8px 10px;border:1px solid #d1d5db;border-radius:8px;font-size:14px}}
.controls input{{flex:1;min-width:220px}}
.pills{{display:flex;gap:6px;flex-wrap:wrap}}
.pill{{padding:6px 12px;border:1px solid #d1d5db;border-radius:999px;background:#fff;cursor:pointer;font-size:13px}}
.pill.active{{background:#111;color:#fff;border-color:#111}}
.card{{background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:18px;margin:14px 0}}
.top{{display:flex;justify-content:space-between;align-items:center}}
.badge{{padding:3px 9px;border-radius:999px;font-size:12px;font-weight:700}}
.badge-exceptional{{background:#dcfce7;color:#166534}}
.badge-high{{background:#dbeafe;color:#1e40af}}
.badge-medium{{background:#fef9c3;color:#854d0e}}
.badge-low{{background:#f3f4f6;color:#374151}}
a{{color:#2563eb;text-decoration:none;font-weight:600}}
h2{{margin:8px 0 4px}}h3{{margin:0 0 10px;color:#4b5563;font-weight:500}}
small{{color:#6b7280}}
</style>
</head>
<body>
<h1>Remote Hunter — Candidate Job Report</h1>
<p><small>Remote-only, technology-only, evidence-backed. Showing <span id="visible-count">{len(ordered)}</span> of {len(ordered)} jobs.</small></p>
<div class="controls">
  <input id="q" type="search" placeholder="Filter by title, company, skill, or gap...">
  <select id="src"><option value="all">All sources</option>{source_options}</select>
  <div class="pills" id="prio-pills">
    <button class="pill active" data-p="all">All</button>
    <button class="pill" data-p="exceptional">Exceptional</button>
    <button class="pill" data-p="high">High</button>
    <button class="pill" data-p="medium">Medium</button>
    <button class="pill" data-p="low">Low</button>
  </div>
</div>
<main id="cards">{"".join(cards)}</main>
<script>
(() => {{
  let prio = "all";
  const q = document.getElementById("q");
  const src = document.getElementById("src");
  const count = document.getElementById("visible-count");
  const cards = Array.from(document.querySelectorAll(".card"));
  function apply() {{
    const term = q.value.trim().toLowerCase();
    const s = src.value;
    let shown = 0;
    for (const c of cards) {{
      const ok = (prio === "all" || c.dataset.priority === prio)
        && (s === "all" || c.dataset.source === s)
        && (!term || c.dataset.search.includes(term));
      c.style.display = ok ? "" : "none";
      if (ok) shown++;
    }}
    count.textContent = String(shown);
  }}
  q.addEventListener("input", apply);
  src.addEventListener("change", apply);
  document.getElementById("prio-pills").addEventListener("click", (e) => {{
    if (!e.target.matches(".pill")) return;
    prio = e.target.dataset.p;
    for (const b of document.querySelectorAll(".pill")) b.classList.toggle("active", b === e.target);
    apply();
  }});
}})();
</script>
</body>
</html>
"""
    Path(path).write_text(html, encoding="utf-8")
