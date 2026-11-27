TRUNCATE clean.sales_line, analytics.fact_order, analytics.dim_customer, analytics.mart_monthly, analytics.mart_cohort RESTART IDENTITY;
INSERT INTO clean.sales_line (
 raw_row_id, invoice_no, stock_code, description, quantity, invoice_date, unit_price, customer_id, country,
 is_cancellation, line_amount, gross_amount, cancellation_amount, net_amount, is_valid, validation_reason)
SELECT raw_row_id, trim(invoice_no), trim(stock_code), NULLIF(trim(description), ''), quantity, invoice_date,
 unit_price, NULLIF(trim(customer_id), ''), NULLIF(trim(country), ''), coalesce(left(trim(invoice_no), 1) = 'C', false),
 COALESCE(quantity, 0) * COALESCE(unit_price, 0),
 CASE WHEN left(trim(invoice_no), 1) <> 'C' AND quantity > 0 AND unit_price >= 0 THEN quantity * unit_price ELSE 0 END,
 CASE WHEN left(trim(invoice_no), 1) = 'C' THEN abs(COALESCE(quantity, 0) * COALESCE(unit_price, 0)) ELSE 0 END,
 CASE WHEN left(trim(invoice_no), 1) <> 'C' AND quantity > 0 AND unit_price >= 0 THEN quantity * unit_price ELSE 0 END
   - CASE WHEN left(trim(invoice_no), 1) = 'C' THEN abs(COALESCE(quantity, 0) * COALESCE(unit_price, 0)) ELSE 0 END,
 invoice_no IS NOT NULL AND trim(invoice_no) <> '' AND stock_code IS NOT NULL AND trim(stock_code) <> ''
   AND quantity IS NOT NULL AND invoice_date IS NOT NULL AND unit_price IS NOT NULL AND unit_price >= 0,
 CASE WHEN invoice_no IS NULL OR trim(invoice_no) = '' THEN 'missing_invoice'
      WHEN stock_code IS NULL OR trim(stock_code) = '' THEN 'missing_stock_code'
      WHEN quantity IS NULL THEN 'missing_quantity' WHEN invoice_date IS NULL THEN 'missing_invoice_date'
      WHEN unit_price IS NULL OR unit_price < 0 THEN 'invalid_unit_price' ELSE 'ok' END
FROM raw.online_retail_ii;
INSERT INTO analytics.fact_order
SELECT invoice_no, min(invoice_date)::date, min(customer_id), min(country), count(*), sum(gross_amount),
 sum(cancellation_amount), sum(net_amount), bool_and(is_cancellation)
FROM clean.sales_line WHERE is_valid GROUP BY invoice_no;
INSERT INTO analytics.dim_customer
SELECT customer_id, min(order_date), max(order_date), count(*), count(*) >= 2
FROM analytics.fact_order WHERE customer_id IS NOT NULL AND NOT is_cancelled GROUP BY customer_id;
INSERT INTO analytics.mart_monthly
SELECT date_trunc('month', order_date)::date, sum(gross_revenue), sum(cancellation_value), sum(net_revenue), count(*) FILTER (WHERE NOT is_cancelled),
 count(DISTINCT customer_id) FILTER (WHERE NOT is_cancelled), count(DISTINCT customer_id) FILTER (WHERE NOT is_cancelled AND customer_id IN
 (SELECT customer_id FROM analytics.dim_customer WHERE observed_repeat))
FROM analytics.fact_order GROUP BY 1;
INSERT INTO analytics.mart_cohort
WITH customer_month AS (
 SELECT customer_id, date_trunc('month', order_date)::date AS activity_month, sum(net_revenue) AS net_revenue, count(*) AS orders
 FROM analytics.fact_order WHERE customer_id IS NOT NULL AND NOT is_cancelled GROUP BY 1,2
), firsts AS (SELECT customer_id, min(activity_month) AS cohort_month FROM customer_month GROUP BY 1),
cohort_sizes AS (SELECT cohort_month, count(*) AS cohort_customers FROM firsts GROUP BY 1),
joined AS (
 SELECT cm.*, f.cohort_month, ((extract(year FROM cm.activity_month) - extract(year FROM f.cohort_month)) * 12
 + extract(month FROM cm.activity_month) - extract(month FROM f.cohort_month))::integer AS months_since_cohort
 FROM customer_month cm JOIN firsts f USING (customer_id)
)
SELECT j.cohort_month, j.activity_month, j.months_since_cohort, cs.cohort_customers,
 count(*), sum(j.orders), sum(j.net_revenue)
FROM joined j JOIN cohort_sizes cs USING (cohort_month)
GROUP BY j.cohort_month, j.activity_month, j.months_since_cohort, cs.cohort_customers;
