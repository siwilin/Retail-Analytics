# Retail Analytics

Reproducible e-commerce analytics portfolio project demonstrating data quality, SQL modelling, business metrics and executive communication. It uses UCI Online Retail II, local PostgreSQL, Psycopg 3, Python and Streamlit.

## Architecture

`raw.online_retail_ii` preserves source rows. `clean.sales_line` contains one typed and validated row per raw line. `analytics.fact_order` contains one row per `InvoiceNo`; `analytics.dim_customer` one row per customer; `analytics.mart_monthly` one row per month; and `analytics.mart_cohort` one row per cohort and activity month. `audit` stores source metadata and quality results.

```text
UCI ZIP → raw.online_retail_ii → clean.sales_line → analytics marts/views → Streamlit
                                      │                       │
                                      └──────────────→ audit.quality_checks
```

The project answers four business questions: how much revenue is observed after cancellations, where revenue and cancellation exposure are concentrated, which products merit operational review, and how customer activity evolves by cohort. The dashboard supports filtering by date and country without changing the metric definitions. The Commercial performance view also reconciles monthly revenue bridges, month-on-month movement, average order value, market-level cancellation exposure and decision signals with minimum-volume safeguards.

## Installation and execution in VS Code

The dashboard supports filtering by date, year, business area and country. Business areas are an explicit portfolio classification (Europe, EMEA, Americas, Oceania, Asia-Pacific and other observed labels), and the selected area scope propagates to KPIs, charts, tables and conclusions. Commercial performance includes monthly revenue bridges, a separate pound-denominated month-on-month change chart, and a territorial dashboard with observed market variables.

Products and customers now include a Pareto view, a product revenue-versus-cancellation diagnostic, a scoped descriptive RFM profile, repeat purchase and cohort analysis, and a transparent territorial map. Product cancellation signals apply minimum volume and gross-revenue thresholds to reduce small-denominator distortions.

The product hotspot threshold is at least £100 gross revenue and 5 non-fully-cancelled orders; the diagnostic chart displays the 75 highest-grossing products. RFM is calculated across all customers in the selected scope, using non-cancelled orders and the latest order date in that scope as the descriptive snapshot. Cohorts use the same date, year and country filters. The map excludes aggregate or non-standard labels that cannot be assigned to a defensible ISO-3 country code, while the complete observed country table remains available above it.

The territory map is a dedicated dashboard section displayed at full width, with the country detail table below it to preserve readability. Its temporal progress slider selects a monthly snapshot, the progress bar shows the position in the observed timeline, the metric selector changes the continuous choropleth gradient, and the selected monthly territory data can be downloaded as CSV. A separate animation combines a play-enabled map with a synchronized time-series view for the selected observed metric; it is descriptive and does not imply causality.

Dashboard reads are cached for ten minutes with Streamlit's data cache, keyed by the SQL statement and selected filters. Map hovers include country, the selected metric, Gross Revenue, Cancellation Value, Net Revenue, Orders and Customers; the companion ranking table provides the same context without relying on hover interaction. Revenue displays use GBP in the table header/column formatting rather than repeating an ambiguous currency suffix on every cell.

The project requires a local PostgreSQL instance. If you clone the repository on another machine, install Python 3.11+, create a virtual environment and copy the environment template:

```powershell
Copy-Item .env.example .env
```

Set local credentials in `.env`. If the project role and database do not exist, temporarily set `POSTGRES_ADMIN_URL` to an administrator connection and run:

```powershell
$env:PYTHONPATH = "src"
python scripts/bootstrap_db.py
python scripts/run_pipeline.py
python scripts/verify.py
python -m pytest
streamlit run dashboard/app.py
```

The first run downloads the original UCI ZIP and stores the Excel file only in `data/raw/`, which is excluded from Git. If bootstrap reports `fe_sendauth: no password supplied`, set the password configured for the local PostgreSQL administrator in `POSTGRES_ADMIN_URL`, or create the `retail_analytics` role and database manually and update `DATABASE_URL`.
`RETAIL_ANALYTICS_DB_PASSWORD` is required when bootstrap creates the project role; the code has no default password. Routine pipeline connections use `DATABASE_URL`, while administrator access is only used by bootstrap.

The reusable agent architecture is documented in [`docs/AGENT_ROLES.md`](docs/AGENT_ROLES.md), and the evidence-based configuration audit is in [`docs/AGENT_AUDIT.md`](docs/AGENT_AUDIT.md). The coordinator may activate at most two subagents at once; deterministic calculations remain in Python, SQL and PostgreSQL.

## Metrics and business decisions

- **Gross revenue:** `quantity * unit_price` from valid positive lines whose `InvoiceNo` does not start with `C`.
- **Cancellations:** absolute value of lines whose `InvoiceNo` starts with `C`.
- **Net revenue:** gross revenue less cancellation value.
- **Orders:** unique invoices aggregated by `InvoiceNo` that are not fully cancelled; mixed invoices retain valid lines.
- **Customers:** non-null customers with at least one non-cancelled order.
- **Observed repeat purchase:** a customer with two or more non-cancelled orders within the data window.
- **Cohorts:** month of first non-cancelled purchase and subsequent monthly activity.
- **Gross average order value:** selected-scope gross revenue divided by non-fully-cancelled orders. The dashboard also shows net revenue per order separately because cancellation activity is booked on cancellation invoices.
- **Cancellation rate:** cancellation value divided by gross revenue; market alerts use a minimum of 20 orders.

Margin, CAC and real churn are not calculated because the dataset lacks costs, investment, exposure and an appropriate inactivity window.

## Quality and reproducibility

Controls cover non-empty rows, duplicate IDs, null dates, negative prices, raw-to-clean reconciliation, line-to-order cardinality, invoices with multiple customers, revenue reconciliation and customer uniqueness. Ingestion records the ZIP SHA-256 and stops if the source changes silently. Queries in `sql/003_transform.sql` use CTEs, aggregations and cohort windows; `sql/005_metrics.sql` uses `LAG` and `RANK`.

The executive report is in [`reports/executive_summary.md`](reports/executive_summary.md). The dashboard shows KPIs, monthly revenue and cancellation trends, market economics, product concentration and cohort activity. `verify` provides the numerical evidence checked against PostgreSQL.

The verified run loaded 1,067,371 rows, with £20,972,594.57 gross revenue, £1,527,415.00 in cancellations and £19,445,179.57 net revenue; 45,331 orders that were not fully cancelled and 5,881 customers. Five negative prices were detected as a controlled warning.

The analytical views in `sql/006_analytical_views.sql` add product performance, descriptive customer RFM inputs and a quality-monitoring summary. The dashboard also includes a product Pareto view, a descriptive RFM-ready customer layer, a 95% confidence interval for observed repeat purchase and a critical quality score.

Presentation labels are standardised through `retail_analytics.presentation.humanize_column_name`, so fields such as `customer_id`, `net_revenue` and `cumulative_share` are shown as `Customer ID`, `Net Revenue` and `Cumulative Share` in user-facing tables.

## Developer workflow

```powershell
make pipeline
make verify
make test
make dashboard
```

For a containerised local PostgreSQL option, run `docker compose up -d postgres`, set `DATABASE_URL` to `127.0.0.1:55432`, and follow the same pipeline commands. PostgreSQL is bound to loopback only.

## Screenshot

Verified screenshot of the dashboard running against local PostgreSQL:

![Retail Analytics dashboard](reports/dashboard.png)

The checked run used a project-isolated local PostgreSQL instance on `127.0.0.1:55432` because the system PostgreSQL service did not allow role creation without administrative elevation. It is still PostgreSQL; `.pg_local/` and its logs are excluded from Git.

## Source and licence

Chen, D. (2012), *Online Retail II*, UCI Machine Learning Repository, DOI 10.24432/C5CG6D (record published in 2019). Page: <https://archive.ics.uci.edu/dataset/502/online+retail+ii>. Download: <https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip>. UCI declares CC BY 4.0. The extraction date is stored in `audit.source_metadata`.

## Future reuse

For a **Portfolio Risk Simulator**, keep the same configuration separation, ingestion, `raw/clean/analytics/audit` layers, versioned SQL, specialist agents and final audit. Replace the source with prices and returns, then add scenarios, assumptions, time-series validation and a risk simulation mart.

For an **A/B experimentation platform**, keep the architecture and replace transformations with assignment, exposure, conversions and guardrails. Add randomisation, contamination, power, confidence intervals and pre-registered decision checks. Neither project is implemented here.

## Status

See [`NEXT.md`](NEXT.md) for the latest milestone status. The repository is published at <https://github.com/siwilin/Retail-Analytics> and the main branch is protected by the GitHub Actions test workflow.
