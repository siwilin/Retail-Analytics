# Agent architecture audit

## Scope and evidence

Audit date: 2026-11-27. Repository audited: `Retail Analytics`, a reproducible Online Retail II portfolio using Python, PostgreSQL, versioned SQL and Streamlit. Evidence inspected before redesign:

- Root instructions: [`AGENTS.md`](../AGENTS.md).
- Agent configuration: [`.codex/config.toml`](../.codex/config.toml) and nine files under [`.codex/agents/`](../.codex/agents/).
- Execution and verification: [`README.md`](../README.md), [`Makefile`](../Makefile), [`pyproject.toml`](../pyproject.toml), [`scripts/`](../scripts/) and [`tests/`](../tests/).
- Data/SQL implementation: [`data/README.md`](../data/README.md), [`sql/`](../sql/) and [`src/`](../src/).
- CI: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml).

The working tree was clean and tracking `origin/main` at the start of this audit. The local `.env`, PostgreSQL files, virtual environments and downloaded data were present on disk but excluded by `.gitignore`; no credential or data file was tracked.

## Configuration findings

| ID | Severity | Finding | Evidence | Action |
| --- | --- | --- | --- | --- |
| A-01 | High | The catalogue had nine agents but no explicit coordinator contract, work hand-off format or milestone gate. | `.codex/config.toml`, all files in `.codex/agents/` | Add a coordinator role and a common output contract in `AGENT_ROLES.md`. |
| A-02 | High | Several agents were narrow descriptions without invocation conditions, required inputs, stopping rules or exact verification outputs. | `.codex/agents/source-explorer.toml`, `ingestion-architect.toml`, `data-quality.toml`, `sql-metrics.toml` | Consolidate into project-usable roles with explicit contracts. |
| A-03 | High | `permissions` are descriptive strings, not enforced sandbox boundaries; the old catalogue did not state that subagents inherit the main session permissions. | All `.codex/agents/*.toml` | Document the real permission model and use procedural review gates. |
| A-04 | Medium | `code-test-reviewer`, `documentation-communicator` and `reproducibility-auditor` overlapped on verification and hand-off quality. | Corresponding TOML files; `README.md` | Keep distinct deliverables but define ownership and sequence. |
| A-05 | Medium | Statistical review existed, but future risk and causal inference work had no documented place in the hierarchy. | `.codex/agents/statistical-reviewer.toml`, `README.md` | Document risk/causal roles as future-only; do not activate them for this project. |
| A-06 | Medium | The repository used deterministic Python/SQL for tests, metrics and quality checks, but the agent catalogue did not explicitly prohibit LLM recomputation of those results. | `scripts/verify.py`, `sql/005_metrics.sql`, `tests/` | Make Python/SQL the source of truth and require agents to cite outputs. |
| A-07 | Low | Model strings in TOML are configuration claims, not proof that those model IDs are available in this account. | `.codex/config.toml`, agent TOMLs | Record observed availability separately from requested/default model preference. |

## Score of the original agents

Scores are 0–5 per criterion: 0 absent, 3 usable with gaps, 5 explicit and independently verifiable. The score is based on the files, not on assumed runtime behaviour.

| Agent | Scope | Invoke | Inputs | Output | Tools/files | Edit limits | Stop/escalate | Overlap | Cost/value | Verification | Total / 50 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `source-explorer` | 4 | 1 | 1 | 1 | 2 | 3 | 1 | 4 | 4 | 1 | 22 |
| `ingestion-architect` | 4 | 1 | 1 | 1 | 2 | 3 | 1 | 3 | 3 | 1 | 20 |
| `data-quality` | 4 | 1 | 1 | 1 | 2 | 3 | 1 | 3 | 4 | 1 | 21 |
| `sql-metrics` | 4 | 1 | 1 | 1 | 2 | 3 | 1 | 3 | 4 | 1 | 21 |
| `statistical-reviewer` | 4 | 1 | 1 | 1 | 2 | 3 | 1 | 4 | 2 | 1 | 20 |
| `code-test-reviewer` | 4 | 1 | 1 | 1 | 2 | 3 | 1 | 2 | 4 | 1 | 20 |
| `documentation-communicator` | 4 | 1 | 1 | 1 | 2 | 3 | 1 | 3 | 4 | 1 | 21 |
| `reproducibility-auditor` | 4 | 1 | 1 | 1 | 2 | 4 | 2 | 2 | 4 | 2 | 23 |
| `prompt-reviewer` | 4 | 4 | 2 | 2 | 2 | 4 | 3 | 4 | 4 | 2 | 31 |

The strongest existing role was `prompt-reviewer` because it had a clear trigger and read-only intent. The main systemic weakness was not individual competence but missing contracts: no agent specified the minimum input, exact artifact, verification command, escalation rule or ownership boundary.

## Responsibility gaps and consolidation

- No owner for coordination, milestone closure or quota checkpoints: add `coordinator`.
- Source discovery and ingestion architecture are sequentially coupled for this project: consolidate as `source-ingestion`.
- SQL modelling and metric definitions share the same SQL source of truth: consolidate as `data-modeling-metrics`.
- Data quality and reproducibility audit are different checks but should share one evidence report and one final gate: consolidate as `quality-reproducibility`.
- Code/test review, visualization review and documentation are separate concerns but small enough for one current-project delivery role with distinct checklists: use `delivery-review`.
- Statistics remains separate because it can block interpretation without editing the pipeline.
- Risk modelling and causal inference are future roles only; this dataset cannot support them as active responsibilities.
- SQL, Python tests, database constraints and CI must perform deterministic calculations. LLMs may interpret, review and propose changes, but must not be the numerical source of truth.

## Runtime verification boundary

The local repository can validate TOML syntax and file contracts. It cannot prove that every named model is available in the account: the model catalogue is controlled by the host. The two read-only architecture probes launched during this audit used the default available session model; this is recorded as observed behaviour, not as proof that every configured model ID is selectable. Their findings are incorporated into the role redesign.

## Architecture smoke test and post-redesign evidence

Two independent read-only subagents were launched concurrently under the two-subagent policy:

1. `Architecture exploration` inspected the root, configuration, agents and execution files. It returned concrete gaps with file links and three verification commands, and made no edits.
2. `Independent architecture review` scored the original setup `5/10`, identified unenforced permissions/parallelism, role overlap, the known bootstrap password and incomplete CI coverage, and made no edits.

The coordinator incorporated the actionable findings. Local post-redesign checks validated seven agent TOMLs, all required contract keys, `max_parallel_agents = 2`, Python compilation and 13 passing tests. `scripts/verify.py` completed against the existing local PostgreSQL state; its only non-passing item remains the documented warning for five negative-price rows. Ruff was not available in the local interpreter, so lint remains delegated to the GitHub Actions workflow.

