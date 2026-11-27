from pathlib import Path
SQL = Path("sql/005_metrics.sql").read_text(encoding="utf-8")
def test_metrics_sql_has_views_and_windows():
    assert "v_kpi_summary" in SQL and "v_monthly_ranked" in SQL
    assert "lag(" in SQL.lower() and "rank() over" in SQL.lower()
def test_metric_names_are_explicit():
    for name in ("gross_revenue", "cancellation_value", "net_revenue", "observed_repeat_customers"):
        assert name in SQL

def test_cohort_size_is_customer_level_not_activity_row_level():
    transform = Path("sql/003_transform.sql").read_text(encoding="utf-8")
    assert "cohort_sizes" in transform and "count(*) AS cohort_customers" in transform
