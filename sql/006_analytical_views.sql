-- Reusable analytical views for product concentration, descriptive RFM and quality monitoring.
CREATE OR REPLACE VIEW analytics.v_product_performance AS
SELECT
    s.stock_code,
    max(s.description) AS description,
    sum(s.gross_amount) AS gross_revenue,
    sum(s.cancellation_amount) AS cancellation_value,
    sum(s.net_amount) AS net_revenue,
    sum(s.quantity) AS units,
    count(DISTINCT s.invoice_no) AS orders,
    count(*) FILTER (WHERE s.is_cancellation) AS cancellation_lines,
    round(100 * sum(s.cancellation_amount) / NULLIF(sum(s.gross_amount), 0), 2) AS cancellation_rate_pct
FROM clean.sales_line s
WHERE s.is_valid
GROUP BY s.stock_code;

CREATE OR REPLACE VIEW analytics.v_customer_rfm AS
WITH snapshot AS (
    SELECT max(order_date) AS snapshot_date FROM analytics.fact_order WHERE NOT is_cancelled
)
SELECT
    customer_id,
    (snapshot.snapshot_date - max(order_date))::integer AS recency_days,
    count(*)::bigint AS frequency_orders,
    round(sum(net_revenue), 2) AS monetary_net_revenue,
    min(order_date) AS first_order_date,
    max(order_date) AS last_order_date
FROM analytics.fact_order CROSS JOIN snapshot
WHERE customer_id IS NOT NULL AND NOT is_cancelled
GROUP BY customer_id, snapshot.snapshot_date;

CREATE OR REPLACE VIEW analytics.v_quality_summary AS
SELECT
    checked_at::date AS checked_date,
    count(*) AS checks,
    count(*) FILTER (WHERE passed) AS passed_checks,
    count(*) FILTER (WHERE severity = 'error' AND NOT passed) AS failing_error_checks,
    count(*) FILTER (WHERE severity = 'warning') AS warnings
FROM audit.quality_checks
GROUP BY checked_at::date;
