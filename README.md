# Remote Hunter

Single-candidate, remote-only technology job discovery, verification, deduplication, heuristic scoring, and report-generation system designed for agentic workflows.

## Candidate Profile Setup
Copy `config/candidate_profile.example.yaml` to `data/processed/candidate_profile.yaml` (gitignored) and update `config/settings.yaml` (or pass your local profile path) to keep personal CVs and contact information strictly local and out of version control.

## Main Outputs
- `data/reports/jobs_latest.html` — visual review report
- `data/reports/jobs_latest.csv` — spreadsheet sorting & filtering
- `data/reports/jobs_latest.json` — machine-readable report
- `data/remote_hunter.sqlite3` — durable SQLite store for jobs, matches, and events

## Core Pipeline
`Discovery -> Verification -> Deduplication -> Scoring/Matching -> Reporting -> Application Prep (Human-in-the-Loop)`

## Remote-Only & Source-Policy Design
- Requires explicit remote-work evidence (a generic occurrence of the word `remote` is not sufficient).
- Source rules are default-deny and configured in `config/source_policies.yaml`. The system never bypasses CAPTCHAs, anti-bot protections, or rate limits, and creates a human checkpoint whenever automation is not permitted.

## Planned Improvements

### P0 — Critical Runtime & Packaging Fixes
- [ ] Fix `None` timestamp comparison `TypeError` in `src/remote_hunter/dedupe.py` when duplicate jobs share the same verification rank
- [ ] Fix broken single-line PowerShell scripts (`scripts/run_greenhouse_all.ps1`, `scripts/run_ashby_all.ps1`)
- [ ] Add `[build-system]` and `src/` package discovery to `pyproject.toml`
- [ ] Use context managers for `sqlite3` connections (`db.py`) and `httpx.Client` adapters, and guard against `None` URLs in `AshbyPublicAdapter`

### P1 — Engine Wiring & Scoring Accuracy
- [ ] Wire `PolicyGuard`, `validate_generated_text`, `db.save_matches()`, `db.event()`, and `config/source_registry.yaml` into `cli.py`
- [ ] Add a `run-all` multi-board CLI command that aggregates results in SQLite before generating reports instead of overwriting per board
- [ ] Fix `scoring/matcher.py`: remove double-counted `skill_component`, switch to word-boundary regex matching (`\b`), normalize mixed-case skill keys, compute real freshness decay from `posted_at`, populate `gaps`, and honor `config/settings.yaml` thresholds
- [ ] Add negated-phrase handling in `verification.py`/`greenhouse.py` (e.g., avoid rejecting *"unlike on-site roles"*)

### P2 — Adapters, UX & CI
- [ ] Add Lever and Remotive/WeWorkRemotely public API adapters behind `PolicyGuard`
- [ ] Add `rich`-formatted CLI summaries, filterable HTML reports, and GitHub Actions CI (`pytest` + `ruff`)
