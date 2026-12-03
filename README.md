# Northbridge Health · Patient Portal (demo)

> **Fictional organisation. Synthetic data. Not for clinical use.** Northbridge Health does not exist; every name, record and lab result in this repository is invented. Never put real patient data in this repository.

A small Flask app used to demonstrate an agentic software delivery workflow on GitHub: issues with clear acceptance criteria, GitHub Copilot, pull requests with tests, GitHub Actions, CodeQL code scanning and repository rulesets.

## What it does

- **Demo sign-in — synthetic users:** pick a patient or clinician identity on the home page. This is not real authentication.
- **Patient lab results** (`/my/results`): only the signed-in patient's released results, with pending results represented by a neutral count.
- **Clinician lab results** (`/clinician/results`): all results with their review status and an action to release pending results.
- **Clinician audit trail** (`/clinician/audit`): recorded result views and releases.

## Run locally (Windows / PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m flask --app app run --host 127.0.0.1 --port 5200
```

Open http://127.0.0.1:5200. To reload the synthetic data:

```powershell
.venv\Scripts\python -m flask --app app reset-db
```

The SQLite database lives in `instance/` (git-ignored). Set `NORTHBRIDGE_SECRET_KEY` to override the dev-only session key.

## Test

```powershell
.venv\Scripts\python -m pytest -q
```

## Repository safeguards

- `CI` workflow runs `pytest` on every pull request.
- `CodeQL` workflow scans Python with `security-extended` queries.
- `Dependency review` blocks pull requests that add dependencies with high-severity vulnerabilities.
- A ruleset on `main` requires review, passing checks and no new high-severity code scanning alerts.
- See [`.github/copilot-instructions.md`](.github/copilot-instructions.md) for the rules Copilot follows in this repo.
