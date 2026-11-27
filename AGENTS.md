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

## Agent operating contract

- `coordinator` owns milestones, prompt preflight, delegation, evidence reconciliation and final closure.
- Keep at most two subagents active simultaneously. A subagent may edit only the repository zone assigned in its prompt; the coordinator must prevent concurrent edits to the same zone.
- Use `prompt-reviewer` before non-trivial delegation. Every delegated result must include file/line references, commands actually run, pass/fail results and unverified assumptions.
- Use Python, SQL, PostgreSQL constraints and CI for deterministic calculations. Agents interpret and review those outputs; they must not replace them with mental arithmetic or invented values.
- Use the local PostgreSQL database only. Do not expose port 5432 or the Docker PostgreSQL port beyond loopback. Never place credentials, raw Excel/ZIP files or database dumps in prompts, reports or Git.
- Separate time when training, validating or comparing future models; never allow future observations to leak into a historical feature or evaluation window.
- Do not assert causality, margin, CAC or real churn for Online Retail II. Escalate unsupported claims to the coordinator.
- At each milestone, run the relevant tests and `python scripts/verify.py`, record the result in `NEXT.md`, and state the exact next command. If usage limits are reached, leave the repository coherent and stop; do not work around the limit.

The `permissions` fields in agent TOML files are operating contracts, not a substitute for runtime sandbox permissions. The coordinator must treat them as review boundaries and report any mismatch between the requested boundary and the actual session permissions.
