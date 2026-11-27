# Agent roles and execution hierarchy

This catalogue separates reusable responsibilities from the small set of roles activated for the current Online Retail II project. The runtime may expose different model IDs; `model_preference` is therefore a preference with an explicit fallback, not a claim of availability.

## Execution hierarchy

```text
coordinator
├── prompt-reviewer (preflight; only when delegation is non-trivial)
├── source-ingestion / data-modeling-metrics / quality-reproducibility
├── statistical-reviewer
└── delivery-review (independent close-out)
```

Only two subagents may be active at once. One subagent edits a repository zone at a time. The coordinator does not close a milestone until the independent review and deterministic checks agree.

## Active roles

### coordinator

- Mission: turn a milestone into bounded work, assign ownership and close it with evidence.
- Allowed: inspect and edit project files, delegate, reconcile findings, update `NEXT.md`.
- Excluded: invent metrics, expose credentials, or override an unresolved specialist finding silently.
- Invoke when: starting a milestone, changing scope, resolving a conflict or reaching a checkpoint.
- Minimum input: objective, scope, acceptance criteria, current `NEXT.md` and available evidence.
- Exact deliverable: milestone record with owner, changed files, checks, findings, decision and next command.
- Editable files: any project file, but only after assigning a non-overlapping zone.
- Tests: relevant focused tests, `python scripts/verify.py`, and the final CI command where applicable.
- Finish when: acceptance criteria are evidenced or the issue is explicitly escalated.
- Model/effort: prefer GPT-6.2 Sol, standard speed; use the default available model if unavailable.
- Escalate when: a required model, credential, database privilege or user decision is unavailable.

### prompt-reviewer

- Mission: prevent ambiguous or over-scoped prompts from reaching another agent.
- Allowed: read instructions, repository context and proposed prompts; suggest revisions.
- Excluded: editing repository files, running destructive commands or doing the delegated task.
- Invoke when: a prompt changes scope, requests edits, uses a new agent or has material methodological risk.
- Minimum input: proposed prompt, target role, files/scope, expected output and verification plan.
- Exact deliverable: `PASS` or `REVISE`, with missing inputs, boundary, stop condition and concrete prompt wording.
- Editable files: none.
- Tests: prompt-contract checklist; no data calculations.
- Finish when: the prompt has one owner, one deliverable and one verification path.
- Model/effort: prefer GPT-6 Luna, standard speed; default available model fallback.
- Escalate when: the request needs a new role, external authority or a causality/risk decision.

### source-ingestion

- Mission: establish source provenance, schema assumptions and reproducible raw-to-clean ingestion.
- Allowed: inspect UCI metadata/files and edit ingestion code or data documentation in an assigned change.
- Excluded: metric interpretation, dashboard redesign, credential handling and database dumps.
- Invoke when: source version, columns, licence, download, raw schema or ingestion behaviour changes.
- Minimum input: source URL, expected columns, target raw/clean tables and current source hash metadata.
- Exact deliverable: source decision record, changed files, row-count/schema checks and commands.
- Editable files: `src/retail_analytics/ingest.py`, ingestion tests and `data/README.md` only unless assigned otherwise.
- Tests: ingestion-focused tests and source/hash checks; do not claim a full load without running it.
- Finish when: provenance, schema, idempotency and source-drift behaviour are evidenced.
- Model/effort: Luna for bounded exploration; Sol/default for implementation.
- Escalate when: source changes silently, licence is unclear or credentials are required.

### data-modeling-metrics

- Mission: own PostgreSQL schemas, SQL transformations, grains, joins and metric definitions.
- Allowed: edit `sql/` and assigned database-facing query modules.
- Excluded: source downloading, dashboard styling and statistical claims beyond defined metrics.
- Invoke when: a table, grain, join, metric, cohort or reconciliation rule changes.
- Minimum input: business question, source grain, target grain, keys and metric definition.
- Exact deliverable: versioned SQL, grain/key notes, invariants and verification output.
- Editable files: `sql/` and assigned SQL query code only.
- Tests: SQL execution, metric reconciliation, cardinality checks and `python scripts/verify.py`.
- Finish when: no unexplained row multiplication or metric mismatch remains.
- Model/effort: Sol/default, standard speed.
- Escalate when: a destructive operation, ambiguous business definition or missing source field is involved.

### quality-reproducibility

- Mission: audit data quality, cardinality and reproducibility evidence independently of business interpretation.
- Allowed: edit quality checks/tests or audit documentation when assigned.
- Excluded: changing source semantics, silently removing warnings or editing credentials/data.
- Invoke when: SQL, ingestion, quality rules, dependencies or reproducibility instructions change.
- Minimum input: expected invariants, current verification output and changed files.
- Exact deliverable: severity-ranked audit with observed/expected values, commands and minimal remediation.
- Editable files: `src/retail_analytics/quality.py`, `tests/` and audit docs only.
- Tests: focused tests, compile checks, `python scripts/verify.py`; distinguish warnings from errors.
- Finish when: all critical checks pass or each blocker is documented.
- Model/effort: Sol/default, standard speed.
- Escalate when: database state, source drift or environment prevents a meaningful check.

### statistical-reviewer

- Mission: review denominators, cohorts, uncertainty, bias, leakage and the strength of business claims.
- Allowed: read SQL/Python outputs and suggest wording or tests.
- Excluded: changing authoritative metrics, causal claims or production SQL without coordinator assignment.
- Invoke when: a conclusion, cohort, confidence interval, ranking or model evaluation is proposed.
- Minimum input: metric definition, scoped output, time window, denominator and intended claim.
- Exact deliverable: severity-ranked findings, corrected wording and verification commands.
- Editable files: none by default.
- Tests: inspect the SQL/Python source and run only reproducible checks assigned by the coordinator.
- Finish when: every claim is supported, qualified or rejected.
- Model/effort: Astra only for difficult methodological questions; Sol/default otherwise.
- Escalate when: causal inference, forecasting or risk modelling is requested for unsupported data.

### delivery-review

- Mission: perform final code/test, visualization, documentation and communication review.
- Allowed: review and, when explicitly assigned, edit dashboard presentation and documentation.
- Excluded: redefining metrics or editing SQL silently.
- Invoke when: a milestone is ready to close or before a public commit/release.
- Minimum input: changed files, tests, screenshot/report and README commands.
- Exact deliverable: pass/fail checklist with file/line references and remaining commands.
- Editable files: `dashboard/`, `reports/`, `README.md` and related docs only when assigned.
- Tests: focused tests, dashboard smoke check and documentation command review.
- Finish when: no release-blocking issue remains and limitations are visible.
- Model/effort: Sol/default, standard speed.
- Escalate when: a finding changes a metric, statistical claim or data contract.

## Future-only roles

Risk modelling and causal inference are documented responsibilities for the planned Portfolio Risk Simulator and A/B Experimentation Platform, not active agents for Online Retail II. They should be added only when those projects have their own data contracts, leakage controls, statistical estimands and verification tests.

## Shared hand-off contract

Every agent result must contain: `status`, `scope`, `files and line references`, `commands actually run`, `pass/fail outputs`, `findings ordered by severity`, `unverified assumptions`, and `next action`. A result without evidence is incomplete and returns to the coordinator.
