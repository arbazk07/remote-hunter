# Remote Hunter

Single-candidate, remote-only technology job discovery, verification, deduplication, heuristic scoring, and report-generation system designed for policy-first agentic workflows.

## Quick Start

```bash
pip install -e ".[test]"
remote-hunter init-db
remote-hunter greenhouse <board_token>
remote-hunter ashby <job_board_name>
remote-hunter lever <company_slug>
remote-hunter remotive --category software-dev
remote-hunter run-all
remote-hunter validate-draft path/to/cover_letter.md
```

## Candidate Profile Setup
Copy `config/candidate_profile.example.yaml` to `data/processed/candidate_profile.yaml` (gitignored) and point `config/settings.yaml` to it (or pass `--config`) so personal CVs and contact information always stay strictly local and out of version control.

## Main Outputs
- `data/reports/jobs_latest.html` — interactive searchable/filterable visual review report
- `data/reports/jobs_latest.csv` — spreadsheet sorting & filtering
- `data/reports/jobs_latest.json` — machine-readable report
- `data/remote_hunter.sqlite3` — durable SQLite store for jobs, matches, and audit events

## Core Pipeline
`Discovery (PolicyGuard) -> Verification -> Deduplication -> SQLite Aggregation -> Evidence-Backed Scoring -> Reporting -> Application Prep (Human-in-the-Loop)`

## Remote-Only & Source-Policy Design
- Requires explicit remote-work evidence while ignoring negated phrases (e.g. *"unlike on-site roles"*).
- Source rules are default-deny and configured in `config/source_policies.yaml`. The system never bypasses CAPTCHAs, anti-bot protections, or rate limits, and creates a human checkpoint whenever automation is not permitted.

## Planned Improvements

### P0 — Critical Runtime & Packaging Fixes
- [x] Fix `None` timestamp comparison `TypeError` in `src/remote_hunter/dedupe.py` when duplicate jobs share the same verification rank
- [x] Fix broken single-line PowerShell scripts (`scripts/run_greenhouse_all.ps1`, `scripts/run_ashby_all.ps1`)
- [x] Add `[build-system]` and `src/` package discovery to `pyproject.toml`
- [x] Use context managers for `sqlite3` connections (`db.py`) and `httpx.Client` adapters, and guard against `None` URLs in `AshbyPublicAdapter` / `GreenhouseAdapter`

### P1 — Engine Wiring & Scoring Accuracy
- [x] Wire `PolicyGuard`, `validate_generated_text` (`validate-draft`), `db.save_matches()`, `db.event()`, and `config/source_registry.yaml` into `cli.py`
- [x] Add a `run-all` multi-board CLI command that aggregates results in SQLite before generating reports instead of overwriting per board
- [x] Fix `scoring/matcher.py`: remove double-counted `skill_component`, switch to word-boundary regex matching, normalize mixed-case skill keys, compute real freshness decay from `posted_at`, populate `gaps`, and honor `config/settings.yaml` thresholds
- [x] Add negated-phrase handling in `verification.py` (e.g., avoid rejecting *"unlike on-site roles"*)

### P2 — Adapters, UX & CI
- [x] Add Lever and Remotive public API adapters behind `PolicyGuard`
- [x] Add `rich`-formatted CLI summaries, interactive filterable HTML reports, expanded `pytest` coverage, and GitHub Actions CI (`pytest` + `ruff`)
