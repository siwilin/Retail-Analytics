# Retail Analytics — agent guide

## Objective

Build a reproducible retail analytics portfolio with Python, PostgreSQL and versioned SQL. The source is UCI Online Retail II; no thesis or NDA-protected data is used.

## Working rules

- Keep `raw`, `clean`, `analytics` and `audit` separate.
- Do not store credentials, the downloaded Excel file or PostgreSQL dumps in Git.
- Define every metric in `README.md` and query it in `sql/005_metrics.sql`.
- Run `verify` after changes to SQL, ingestion or metrics.
- Do not claim causality, margin, CAC or real churn: the dataset does not contain costs, exposure or a sufficient inactivity window.

## Workflow

1. `$env:PYTHONPATH = "src"`
2. `python scripts/bootstrap_db.py`
3. `python scripts/run_pipeline.py`
4. `python scripts/verify.py`
5. `streamlit run dashboard/app.py`

Reusable project agents are stored in `.codex/agents/`.
