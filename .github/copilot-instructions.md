# Copilot instructions — Northbridge Health patient portal

Northbridge Health is a fictional organisation. This repository is a demo and uses synthetic data only.

- Use synthetic data only. Never add real patient data, real names or real identifiers to code, tests, fixtures or docs.
- Never log patient identifiers or clinical values: no patient names, MRNs, dates of birth or result values in log messages. Log ids only (for example `patient_id=1 result_id=3`).
- Parameterized SQL only (`?` placeholders with sqlite3). Never build SQL with f-strings, `%` or string concatenation from request data.
- Every access to a patient's results, and every result release, must write an `audit_events` row (timestamp, actor id, actor role, action, patient id, result id).
- Patients may only see their own released results. When a patient asks for a record they do not own, return 404 (do not reveal that it exists).
- For every change, add pytest tests for authorization and audit behaviour, and keep existing tests passing (`pytest -q`).
- Stack: Python 3.12, Flask, stdlib `sqlite3`, Jinja templates, one CSS file in `app/static/portal.css`. Do not add new dependencies without a clear reason.
