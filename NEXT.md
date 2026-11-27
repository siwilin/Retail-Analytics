# Status and next step

## Completed milestones

- Environment inspection: the repository was initially empty; PostgreSQL 18 was active locally and `psql` was located outside `PATH`.
- Python: a local portable runtime was prepared because no interpreter was available on `PATH`. Dependencies were installed.
- Initial architecture: layers, reusable agents, UCI ingestion, versioned SQL, quality checks, metrics, dashboard and tests were created.
- Independent audit: invalid clean rows, mixed invoices, monthly customers, invoice-customer cardinality and SHA-256 checks were corrected; pure rules and behavioural tests were added.
- Executive experience: the dashboard, README and executive report were translated into English and refreshed with verified results.
- Dashboard upgrade: added date/country filters, product Pareto, descriptive RFM inputs, quality score and repeat-rate confidence interval.
- Engineering upgrade: added versioned analytical views, Docker Compose, Make targets, Ruff configuration, CI workflow and expanded tests.
- Communication upgrade: added dynamic executive conclusions, a cumulative Pareto curve, and reusable column-label formatting for user-facing tables.
- Commercial performance upgrade: added a reconciled monthly revenue bridge, month-on-month change, average order value, market gross/cancellation/net economics, market cancellation-rate safeguards and decision signals.

## Optional follow-up

1. To use the system PostgreSQL service on `localhost:5432`, a Windows administrator must create the role and database and update `.env`; the project currently runs on the isolated PostgreSQL instance at `127.0.0.1:55432`.
2. For a fresh run, execute the pipeline, verification, tests and dashboard commands from the README.

## Verification completed

- `pytest`: 13 passed after the analytical and statistical extensions.
- `compileall`: passed for `src/`, `scripts/` and `dashboard/`.
- `pg_isready`: both PostgreSQL endpoints were operational.
- The dashboard loaded successfully at `http://127.0.0.1:8501/` after the English-language update.

## Verified project milestone

- Project-local PostgreSQL instance running on `127.0.0.1:55432` because the system service did not allow role creation without elevation.
- 1,067,371 rows loaded; transformations, metrics and quality checks executed.
- `verify` passed all error-severity checks; five negative prices remain as a documented warning.
- `reports/dashboard.png` was generated from Streamlit and the README/executive report contain verified results.
- `sql/006_analytical_views.sql` creates product, customer RFM and quality-monitoring views successfully.
- Dashboard reload verified the Pareto chart, product table, RFM table and English business conclusions.
- Dashboard reload verified the Commercial performance tab, including GBP-formatted KPIs, monthly trend sections, market table labels and decision signals.
- Visual refinement: moved GBP to table captions, removed repeated currency prefixes from monthly and market tables, highlighted May 2011 on the monthly revenue chart and added a highlighted market cancellation-rate chart for Norway.
- Territorial upgrade: added a global year selector, a country-level observed-metrics dashboard, a revenue-versus-cancellation territorial operating map and a separate pound-denominated MoM change chart.
- Product and customer upgrade: added a product economics diagnostic, minimum-denominator safeguards for cancellation hotspots, scoped descriptive RFM profiles, customer-profile distribution and a map metric selector for observed country-level performance.
- Reviewer follow-up completed: RFM and cohort views now use all scoped customers and the sidebar filters; product hotspots handle empty scopes; the Pareto title, positive-revenue denominator, top-75 disclosure, complete country table and GBP labels were clarified. Remaining extension ideas are documented in the README rather than implemented.
- Time-series safeguard: month-on-month changes are now calculated only for consecutive calendar months, preventing non-adjacent year selections from being presented as MoM movements.
- Territory-map UX: moved the choropleth into its own tab and added a monthly progress slider, visual progress bar, observed-metric selector, metric-specific gradient/formatting and CSV download for the selected snapshot.
- Performance and map detail: cached read-only dashboard queries for ten minutes and added country plus Gross Revenue, Cancellation Value, Net Revenue, Orders and Customers to map hover context and the companion ranking table.
- Territory experience: added a full-width map layout with a continuous numeric colour scale, a readable country table below the map, an animated map plus time-series progression, and a business-area selector whose scope propagates through all dashboard metrics and conclusions.
- Visual contrast refinement: replaced pale default sequential palettes with saturated high-contrast gradients so low-value countries, products and customer segments remain visible on the dark dashboard background.
- Animation correction: cancellation-rate legends now use percentage-point formatting without double multiplication, and the territory animation includes a descending cumulative-by-country bar chart for the selected metric.
- Dynamic ranking refinement: cumulative animation frames now rebuild the country ranking monthly, display rank labels such as `#1 · Belgium`, and allow countries to move up or down as their observed cumulative values change.
- Animation stability refinement: each frame now keeps the same 20-country canvas, fills absent observations with zero, fixes the axis ranges, and uses standard Play/Pause controls with zero-duration transitions.
- Cancellation animation refinement: the cancellation view now animates cumulative cancelled objects and, separately, the revenue-weighted average observed cancellation rate; cumulative cancellation rate is not used. Monthly ranks are reversed in the horizontal layout so the leader is displayed at the top, with fixed controls and integer object labels.
- Animation display refinement: Play/Pause controls are positioned in the chart header, rankings use descending values with the leader at the top, and both animated bar charts cap the display axis at the 95th percentile while preserving raw values in hover text and labels for outliers.
- Filter stability fix: area and country selections now compose as SQL intersections instead of replacing the area clause while retaining its parameter, preventing placeholder/parameter mismatches when users combine filters.
- PostgreSQL filter fix: multi-select values for years, business areas and countries are now passed as Python lists so Psycopg 3 adapts them to PostgreSQL arrays for `ANY(%s)` instead of malformed record literals.
- Animation continuity fix: cumulative frames now use the latest observed value as of each month, and the weighted-average rate animation is densified across the country-month grid so inactive months do not reset countries to zero or drop them from the ranking.
- Prompt and weighted-average refinement: added `.codex/agents/prompt-reviewer.toml`; the cancellation-rate ranking is now selected from the full-period weighted average, while each animated frame shows the cumulative weighted average through that month.

## Model substitution

The account did not expose GPT-6 Luna, GPT-6.2 Sol or GPT-6.2 Astra IDs. They were documented as project roles in `.codex/agents/`, while delegated exploration used the default available model.

## Agent architecture audit checkpoint — 2026-11-27

- Completed evidence-based audit in `docs/AGENT_AUDIT.md` and independent read-only architecture review.
- Consolidated the active catalogue around `coordinator`, `prompt-reviewer`, `source-ingestion`, `data-modeling-metrics`, `quality-reproducibility`, `statistical-reviewer` and `delivery-review`; future risk and causal roles are documented in `docs/AGENT_ROLES.md` rather than activated.
- Added shared hand-off requirements, explicit edit zones, stop/escalation rules and the two-subagent policy in `docs/AGENT_ROLES.md` and `AGENTS.md`.
- Removed the known default database password from `scripts/bootstrap_db.py`; bootstrap now requires `DATABASE_URL` and `RETAIL_ANALYTICS_DB_PASSWORD`.
- Real architecture test completed: two independent read-only subagents inspected the repository. Both returned file-referenced findings without editing files; their findings are recorded in `docs/AGENT_AUDIT.md`.
- Verification after these changes: run `$env:PYTHONPATH = "src"`, `python scripts/verify.py`, `python -m pytest`, and `python -m compileall -q dashboard src scripts`. The current local database verification and tests should be rerun after the bootstrap change.
- Next exact step: run the four commands above, then have `delivery-review` audit the public commit before any further scope change.
