# Source research used for V2 adapter/policy design

The adapter/policy design was checked against current official documentation on 2026-10-05.

- Greenhouse Job Board API: public GET endpoints expose published job-board data without authentication; application submission requires employer-side API credentials.
- Ashby public Job Postings API: documented public job-board endpoint returns currently published job postings and can include compensation.
- LinkedIn: third-party software that scrapes or automates activity on the site is prohibited; this project therefore uses the supplied LinkedIn material as input rather than automating LinkedIn.
- Indeed: current terms prohibit unauthorized automated/bulk applications and automated access; it remains disabled by default unless official tooling or explicit permission applies.

Do not treat these notes as permanent. Before enabling a new source or browser automation route, re-check its current official rules and documentation.
