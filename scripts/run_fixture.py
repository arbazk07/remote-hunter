from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime
import yaml
from remote_hunter.models import Job
from remote_hunter.cli import load_profile, process_jobs

root=Path(__file__).resolve().parents[1]
with open(root/'config/settings.yaml',encoding='utf-8') as f:
    settings=yaml.safe_load(f)
profile=load_profile(str(root/settings['candidate']['profile_path']))
data=json.loads((root/'data/fixtures/jobs.json').read_text(encoding='utf-8'))
jobs=[Job(**x) for x in data]
# fixture timestamps are strings; Pydantic parses them
jobs,pairs=process_jobs(profile,jobs,settings)
print(f'Fixture jobs: {len(jobs)} | included: {len(pairs)}')
print('Report:', root/settings['report']['html_path'])
