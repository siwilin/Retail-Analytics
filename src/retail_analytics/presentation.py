"""Presentation helpers shared by dashboards and reports."""

from collections.abc import Iterable

_LABEL_OVERRIDES = {
    "customer_id": "Customer ID",
    "invoice_no": "Invoice No",
    "stock_code": "Stock Code",
    "source_row_number": "Source Row Number",
    "net_revenue": "Net Revenue",
    "gross_revenue": "Gross Revenue",
    "cancellation_value": "Cancellation Value",
    "cancellation_rate_pct": "Cancellation Rate (%)",
    "cancellation_rate": "Cancellation Rate",
    "cumulative_share": "Cumulative Share",
    "gross_average_order_value": "Gross Average Order Value",
    "net_revenue_per_order": "Net Revenue Per Order",
    "mom_net_revenue_change": "MoM Net Revenue Change",
    "months_since_cohort": "Months Since Cohort",
    "active_customers": "Active Customers",
    "monetary_net_revenue": "Monetary Net Revenue",
    "frequency_orders": "Frequency (Orders)",
    "recency_days": "Recency (Days)",
}


def humanize_column_name(name: str) -> str:
    """Convert database-style column names into readable business labels."""
    key = str(name).strip().lower()
    if key in _LABEL_OVERRIDES:
        return _LABEL_OVERRIDES[key]
    words = key.replace("_", " ").split()
    return " ".join("ID" if word == "id" else word.upper() if word in {"gbp", "rfm", "sql"} else word.capitalize() for word in words)


def humanize_columns(columns: Iterable[str]) -> list[str]:
    """Humanize a collection of database column names in display order."""
    return [humanize_column_name(column) for column in columns]
