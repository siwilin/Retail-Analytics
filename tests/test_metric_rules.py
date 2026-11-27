from retail_analytics.metric_rules import is_fully_cancelled_order, line_amounts, proportion_confidence_interval, rfm_band
from retail_analytics.presentation import humanize_column_name, humanize_columns

def test_mixed_invoice_keeps_valid_sales_lines():
    assert not is_fully_cancelled_order([False, True])
    assert is_fully_cancelled_order([True, True])

def test_line_metric_reconciliation():
    assert line_amounts(2, 5, False) == (10.0, 0.0, 10.0)
    assert line_amounts(-2, 5, True) == (0.0, 10.0, -10.0)

def test_proportion_confidence_interval_is_bounded():
    low, high = proportion_confidence_interval(72, 100)
    assert 0 <= low <= 0.72 <= high <= 1

def test_rfm_band_uses_three_ordered_bands():
    assert rfm_band(1, (2, 4)) == 1
    assert rfm_band(3, (2, 4)) == 2
    assert rfm_band(5, (2, 4)) == 3

def test_business_column_labels_are_humanized():
    assert humanize_column_name("customer_id") == "Customer ID"
    assert humanize_column_name("net_revenue") == "Net Revenue"
    assert humanize_columns(["stock_code", "gross_revenue"]) == ["Stock Code", "Gross Revenue"]
