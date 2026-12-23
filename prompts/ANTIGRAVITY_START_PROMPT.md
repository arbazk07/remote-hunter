# COPY/PASTE THIS INTO GOOGLE ANTIGRAVITY

Open this repository as the main workspace. Read `README.md`, `prompts/MASTER_AGENT.md`, `data/processed/candidate_profile.yaml`, and `data/processed/PROFILE_REVIEW.md` before making changes.

You are taking over an existing V2 single-candidate remote-tech job hunting system. The candidate material is already supplied under `data/raw/candidate/`. Do not ask me to re-enter the CV unless a file is unreadable.

## Objective
Build this into a production-quality local job-hunting assistant that continuously discovers genuine remote technology jobs for <CANDIDATE_NAME>, verifies them, scores them against his actual experience, removes duplicates, and creates a high-quality daily report. It should also prepare truthful application packets and assist with permitted application workflows.

## First tasks
1. Inspect every existing file.
2. Run the existing test suite.
3. Validate the candidate profile against the supplied CV and LinkedIn evidence. Preserve every source conflict.
4. Implement the V2 data model, matching, verification, dedupe, reporting and adapter interfaces.
5. Implement the Greenhouse public job-board adapter and Ashby public job-posting adapter.
6. Add a browser discovery layer for official company career pages that is policy-gated and defaults to read-only discovery.
7. Add a source registry so many company job boards can be added without changing core code.
8. Add idempotent SQLite persistence and run-level metrics.
9. Add tests for remote verification, dedupe, matching, source policy and truth constraints.
10. Generate a sample report from fixture data.

## Operating behavior
- Search broadly: backend, full-stack, Python, Django/Flask/FastAPI, AWS/cloud, platform, distributed systems, AI/ML, data engineering, DevOps, lead/staff/architect and plausible moderate roles.
- Remote only.
- Do not reject strong opportunities merely because they are senior.
- Do not invent candidate facts.
- Do not use LinkedIn scraping/automation. LinkedIn material in the repository is already provided.
- Never bypass CAPTCHAs, anti-bot protections, access controls, rate limits or bans.
- Never create fake candidate accounts.
- Never submit an application through a source unless the source's current rules/integration explicitly permit that automation.
- When anything requires human action, create a persistent HUMAN_CHECKPOINT item.

## Important
Do not “solve” a blocked site by weakening the safety/policy layer. The policy layer is part of the product.

## Definition of done
A user on Windows can run one command or one Antigravity task to:
- discover jobs;
- verify them;
- score them;
- generate `data/reports/jobs_latest.html`, `.csv`, and `.json`;
- see only remote, relevant, deduplicated, evidence-backed jobs in the high-priority view;
- open official application links;
- see persistent checkpoints for anything that needs human action.

After implementation, run all tests and demonstrate the pipeline with fixtures.
