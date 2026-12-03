# Security policy

This repository is a fictional demo (Northbridge Health) that runs on synthetic data. It is not for clinical use. Never put real patient data in this repository.

## Reporting a vulnerability

Please use GitHub private vulnerability reporting (**Security → Report a vulnerability**) instead of opening a public issue.

## Safeguards in this repository

- CodeQL code scanning (`security-extended` queries) on every pull request and on `main`.
- Dependency review on pull requests; Dependabot alerts enabled.
- Secret scanning with push protection.
- A repository ruleset on `main` requires a pull request with one approval, passing tests and CodeQL, and no new high or critical code scanning alerts.
