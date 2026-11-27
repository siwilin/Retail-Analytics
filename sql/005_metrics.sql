CREATE OR REPLACE VIEW analytics.v_kpi_summary AS
SELECT round(coalesce(sum(gross_revenue), 0), 2) AS gross_revenue,
 round(coalesce(sum(cancellation_value), 0), 2) AS cancellation_value,
 round(coalesce(sum(net_revenue), 0), 2) AS net_revenue, coalesce(sum(orders), 0)::bigint AS orders,
 coalesce(sum(customers), 0)::bigint AS customer_months,
 (SELECT count(*) FROM analytics.dim_customer)::bigint AS customers,
 (SELECT count(*) FROM analytics.dim_customer WHERE observed_repeat)::bigint AS observed_repeat_customers
FROM analytics.mart_monthly;
CREATE OR REPLACE VIEW analytics.v_monthly_ranked AS
WITH monthly AS (
 SELECT *, lag(net_revenue) OVER (ORDER BY month_start) AS previous_net_revenue,
 rank() OVER (ORDER BY net_revenue DESC) AS revenue_rank FROM analytics.mart_monthly
)
SELECT *, round(100 * (net_revenue - previous_net_revenue) / NULLIF(previous_net_revenue, 0), 2) AS mom_net_revenue_pct FROM monthly;
