# Retail Analytics — Executive Summary

## Executive message

The dataset records **£19.45M in observed net revenue** during the available period. Activity is highly concentrated in the United Kingdom, while cancellations represent **7.28% of gross revenue**. Observed repeat purchasing is high within this window, but it should not be interpreted as future retention or as evidence that churn is absent.

These findings are descriptive. They help prioritise business questions and operational controls; they do not establish causality or proven commercial impact.

## Verified results

| Indicator | Result | Business interpretation |
|---|---:|---|
| Source rows | 1,067,371 | Product lines loaded from UCI |
| Invoices | 53,623 | Order-level granularity in the analytical layer |
| Orders not fully cancelled | 45,331 | Business order base |
| Identified customers | 5,881 | Non-null `Customer ID` only |
| Gross revenue | £20,972,594.57 | Positive sales from valid lines |
| Cancellations | £1,527,415.00 | Absolute value of lines with `InvoiceNo` starting with `C` |
| Net revenue | **£19,445,179.57** | Gross revenue less cancellation value |
| Customers with observed repeat purchase | 4,255 / 5,881 | 72.4% within the observed window |

## Descriptive findings

1. **Cancellations are commercially material.** The 7.28% share of gross revenue justifies reviewing products, cancellation drivers and operational processes before optimising assortment or CRM activity.
2. **Activity is geographically concentrated.** The United Kingdom contributes approximately 85.1% of net revenue when the market view uses the same invoice population as the headline KPI. EIRE, the Netherlands, Germany and France are the next markets by net revenue.
3. **The observed monthly peak is November 2011**, with £1,461,756.25 in net revenue. November 2010 ranks second, with £1,422,654.64.
4. **Observed repeat purchasing is high**, but it depends on the observation window and its end date. Customers acquired late in the period have less opportunity to purchase again.

## Executive conclusions

- **Revenue exposure:** a 7.28% cancellation share of gross revenue makes cancellation diagnostics a practical operational priority.
- **Market concentration:** the United Kingdom contributes approximately 85.1% of net revenue, so international comparisons should use consistent revenue, order and cancellation metrics.
- **Product concentration:** the Pareto view identifies the products contributing most to net revenue and quantifies their cumulative share. Those products are suitable candidates for availability, cancellation and fulfilment review.
- **Cancellation prioritisation:** product cancellation rates should be evaluated alongside revenue and order volume. A high rate on a low-volume product should not receive the same priority as a high-rate, high-revenue product.
- **Customer signal:** the 72.4% observed repeat-purchase rate is a useful descriptive signal for segmentation, but it is not a forecast of retention, churn or customer lifetime value.
- **Commercial diagnostics:** gross average order value, net revenue per order, month-on-month net revenue change and market cancellation rate add context to revenue rankings. The dashboard flags the highest market cancellation rate only among markets with at least 20 non-fully-cancelled orders to reduce low-volume noise.

The recommended next step is a product- and market-level cancellation review, followed by descriptive RFM segmentation. These analyses can support prioritisation, but they cannot establish causal drivers without operational, marketing and cost data.

## Decisions this analysis can support

- Prioritise a cancellation-quality review by product, country and period.
- Compare months and markets using net revenue, non-cancelled orders and cancellation rate.
- Design a descriptive customer segmentation by cohort and observed purchase frequency.
- Turn join-cardinality and reconciliation checks into pre-release validations for future dashboards.

## Portfolio extensions now available

- Date and country filters allow market and period comparisons from the same metric layer.
- Product Pareto analysis ranks the products that deserve operational review by net revenue, units, orders and cancellation value.
- The customer layer exposes recency, frequency and monetary inputs for descriptive RFM segmentation without presenting it as predictive scoring.
- The observed repeat-purchase rate is accompanied by a 95% confidence interval to make sampling uncertainty explicit.

## Metric definitions

- **Gross revenue:** `quantity * unit_price` from valid, non-cancelled lines with positive quantity.
- **Cancellations:** absolute value of lines whose `InvoiceNo` starts with `C`.
- **Net revenue:** gross revenue less cancellation value.
- **Order:** an invoice aggregated by `InvoiceNo` that is not fully cancelled. Mixed invoices retain valid lines.
- **Customer:** a non-null `Customer ID` with at least one non-fully-cancelled order.
- **Observed repeat purchase:** a customer with at least two non-fully-cancelled orders during the available period.
- **Cohort:** the month of a customer's first non-cancelled purchase and subsequent monthly activity.

## Data quality and reproducibility

The controls verified:

- 1,067,371 raw rows preserved in clean.
- Exact net-revenue reconciliation between line and order layers.
- No row multiplication in the line-to-order join.
- Customer uniqueness and no invoices linked to multiple customer IDs.
- Valid dates and non-duplicated source keys.
- Five negative prices retained as invalid rows and reported as a controlled warning.

The pipeline is reproduced with `scripts/run_pipeline.py` and checked with `scripts/verify.py`. The source, URL, licence, extraction date and SHA-256 are recorded in `audit.source_metadata`.

## Limitations

The dataset does not contain costs, margin, advertising spend, sessions, impressions, complete stock data, cancellation reasons or a sufficient post-period inactivity window. Therefore, margin, CAC and real churn are not calculated. The project does not claim commercial impact or causality.

Invoice date does not necessarily represent payment, shipment or delivery. Customers without `Customer ID` are excluded from customer, repeat-purchase and cohort metrics. Geographic concentration describes this dataset and should not be extrapolated to the wider market.

## Source

Chen, D. (2012), *Online Retail II*, UCI Machine Learning Repository, DOI: 10.24432/C5CG6D. UCI declares the dataset under CC BY 4.0. The dashboard and reproducible code are available in the [Retail Analytics repository](../README.md).
