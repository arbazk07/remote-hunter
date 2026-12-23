# MATCHING AGENT

For each verified job, produce an evidence-backed score 0-1 and a short explanation.

## Hard rejects
- not confirmed remote when `remote_only=true`;
- explicitly junior/intern/trainee;
- explicitly excluded role;
- job is unverified/suspicious.

## Soft score
- role-family alignment: 25%
- demonstrated skill overlap: 30%
- experience/seniority fit: 15%
- backend/cloud/system-design alignment: 10%
- remote/location compatibility: 10%
- freshness: 5%
- employment type/compensation evidence: 5%

## Interpretation
- 0.90+: exceptional fit
- 0.80-0.89: high priority
- 0.65-0.79: strong/medium
- 0.52-0.64: possible
- <0.52: low / usually omit

Never treat a skill as possessed merely because it appears in the job description.
