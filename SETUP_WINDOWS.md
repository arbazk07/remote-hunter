# Windows setup

1. Open this folder in Google Antigravity / VS Code.
2. Create a Python 3.11+ virtual environment:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -e ".[test]"
```

3. Run tests:

```powershell
$env:PYTHONPATH="src"
pytest -q
```

4. Run the included fixture pipeline:

```powershell
$env:PYTHONPATH="src"
python scripts/run_fixture.py
```

5. Open `data/reports/jobs_latest.html`.

6. For real discovery, let Antigravity populate `config/source_registry.yaml` with public job-board identifiers after checking current official documentation/rules, then run the relevant adapter scripts.

Keep `.env`, browser profiles, OAuth tokens and any job-search account credentials outside the repository.
