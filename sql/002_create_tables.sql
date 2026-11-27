CREATE TABLE IF NOT EXISTS raw.online_retail_ii (
    raw_row_id BIGSERIAL PRIMARY KEY,
    invoice_no TEXT, stock_code TEXT, description TEXT, quantity NUMERIC,
    invoice_date TIMESTAMP, unit_price NUMERIC, customer_id TEXT, country TEXT,
    source_row_number INTEGER NOT NULL, extracted_at TIMESTAMPTZ NOT NULL
);
CREATE TABLE IF NOT EXISTS audit.source_metadata (
    source_metadata_id BIGSERIAL PRIMARY KEY, source_name TEXT NOT NULL,
    source_url TEXT NOT NULL, license TEXT NOT NULL, extracted_at TIMESTAMPTZ NOT NULL,
    row_count BIGINT NOT NULL, source_sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS clean.sales_line (
    sales_line_id BIGSERIAL PRIMARY KEY, raw_row_id BIGINT NOT NULL UNIQUE REFERENCES raw.online_retail_ii(raw_row_id),
    invoice_no TEXT, stock_code TEXT, description TEXT,
    quantity NUMERIC, invoice_date TIMESTAMP, unit_price NUMERIC,
    customer_id TEXT, country TEXT, is_cancellation BOOLEAN NOT NULL, line_amount NUMERIC NOT NULL,
    gross_amount NUMERIC NOT NULL, cancellation_amount NUMERIC NOT NULL, net_amount NUMERIC NOT NULL,
    is_valid BOOLEAN NOT NULL, validation_reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS analytics.fact_order (
    invoice_no TEXT PRIMARY KEY, order_date DATE NOT NULL, customer_id TEXT, country TEXT,
    line_count BIGINT NOT NULL, gross_revenue NUMERIC NOT NULL, cancellation_value NUMERIC NOT NULL,
    net_revenue NUMERIC NOT NULL, is_cancelled BOOLEAN NOT NULL
);
CREATE TABLE IF NOT EXISTS analytics.dim_customer (
    customer_id TEXT PRIMARY KEY, first_order_date DATE NOT NULL, last_order_date DATE NOT NULL,
    order_count BIGINT NOT NULL, observed_repeat BOOLEAN NOT NULL
);
CREATE TABLE IF NOT EXISTS analytics.mart_monthly (
    month_start DATE PRIMARY KEY, gross_revenue NUMERIC NOT NULL, cancellation_value NUMERIC NOT NULL,
    net_revenue NUMERIC NOT NULL, orders BIGINT NOT NULL, customers BIGINT NOT NULL, repeat_customers BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS analytics.mart_cohort (
    cohort_month DATE NOT NULL, activity_month DATE NOT NULL, months_since_cohort INTEGER NOT NULL,
    cohort_customers BIGINT NOT NULL, active_customers BIGINT NOT NULL, orders BIGINT NOT NULL,
    net_revenue NUMERIC NOT NULL, PRIMARY KEY (cohort_month, activity_month)
);
CREATE TABLE IF NOT EXISTS audit.quality_checks (
    quality_check_id BIGSERIAL PRIMARY KEY, check_name TEXT NOT NULL, severity TEXT NOT NULL,
    passed BOOLEAN NOT NULL, observed_value NUMERIC, expected_value NUMERIC, details TEXT,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE clean.sales_line ALTER COLUMN invoice_no DROP NOT NULL;
ALTER TABLE clean.sales_line ALTER COLUMN stock_code DROP NOT NULL;
ALTER TABLE clean.sales_line ALTER COLUMN quantity DROP NOT NULL;
ALTER TABLE clean.sales_line ALTER COLUMN invoice_date DROP NOT NULL;
ALTER TABLE clean.sales_line ALTER COLUMN unit_price DROP NOT NULL;
ALTER TABLE audit.source_metadata ADD COLUMN IF NOT EXISTS source_sha256 TEXT;
