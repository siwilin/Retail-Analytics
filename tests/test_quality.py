from pathlib import Path
SQL = Path("sql/004_quality.sql").read_text(encoding="utf-8")
def test_quality_checks_cover_requested_risks():
    for check in ("raw_not_empty", "raw_row_id_unique", "valid_dates", "non_negative_price", "order_line_cardinality", "metric_reconciliation", "customer_cardinality"):
        assert check in SQL
def test_cancellation_definition_is_documented_in_transform():
    transform = Path("sql/003_transform.sql").read_text(encoding="utf-8")
    assert "left(trim(invoice_no), 1) = 'C'" in transform and "cancellation_amount" in transform

def test_invoice_and_source_reproducibility_controls_exist():
    quality = Path("sql/004_quality.sql").read_text(encoding="utf-8")
    schema = Path("sql/002_create_tables.sql").read_text(encoding="utf-8")
    transform = Path("sql/003_transform.sql").read_text(encoding="utf-8")
    assert "invoice_customer_cardinality" in quality
    assert "source_sha256" in schema
    assert "bool_and(is_cancellation)" in transform

def test_source_change_is_not_silent():
    ingest = Path("src/retail_analytics/ingest.py").read_text(encoding="utf-8")
    assert "source_sha256" in ingest and "changed SHA-256" in ingest

def test_analytical_views_are_versioned():
    views = Path("sql/006_analytical_views.sql").read_text(encoding="utf-8")
    assert "v_product_performance" in views
    assert "v_customer_rfm" in views
    assert "v_quality_summary" in views
