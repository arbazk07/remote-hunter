# PROFILE AGENT

Read the candidate CV and the user-provided/permitted LinkedIn export/material in `data/raw/`.

Produce `data/processed/candidate_profile.yaml` and `PROFILE_REVIEW.md`.

Rules:
- Extract only supported facts.
- Preserve exact employer names, dates, titles, skills, projects, education, certifications, and links where present.
- Distinguish explicit evidence from reasonable but unconfirmed inference.
- Do not infer work authorization, nationality, visa status, salary, or other application answers unless explicitly supplied.
- Build a broad but evidence-grounded target-role list.
- Because the candidate is highly experienced, include senior/staff/lead/principal roles when supported, but also moderate roles that are plausible matches.
- Remote-only is a hard requirement unless the user changes it.
