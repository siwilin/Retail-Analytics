import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from retail_analytics.db import connect
from retail_analytics.metric_rules import rfm_band
from retail_analytics.presentation import humanize_columns

st.set_page_config(page_title="Retail Analytics | Executive view", page_icon="🛒", layout="wide")

st.markdown(
    """
    <style>
    .block-container {max-width: 1400px; padding-top: 2rem; padding-bottom: 3rem;}
    .hero {padding: 1.5rem 1.7rem; border-radius: 18px; background: linear-gradient(135deg, #102a43 0%, #1f4e79 100%); color: white; margin-bottom: 1.2rem;}
    .hero h1 {font-size: 2.5rem; margin: 0 0 .35rem 0; color: white;}
    .hero p {font-size: 1.08rem; max-width: 950px; margin: 0; color: #e6f0fa; line-height: 1.55;}
    .insight {padding: 1rem 1.1rem; border-radius: 12px; background: #f5f8fb; border-left: 5px solid #2f80ed; min-height: 130px;}
    .insight h4 {margin: 0 0 .35rem 0; color: #102a43;}
    .insight p {margin: 0; line-height: 1.45; color: #334e68;}
    </style>
    """,
    unsafe_allow_html=True,
)


def query_df(conn, sql: str, params: tuple = ()) -> pd.DataFrame:
    return pd.DataFrame([dict(row) for row in conn.execute(sql, params).fetchall()])


@st.cache_data(ttl=600, show_spinner=False)
def query_df_cached(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Cache read-only dashboard queries to avoid rerunning PostgreSQL on every widget change."""
    with connect() as cached_conn:
        return query_df(cached_conn, sql, params)


def proportion_ci(successes: int, total: int) -> tuple[float, float]:
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    margin = 1.96 * (p * (1 - p) / total) ** 0.5
    return max(0.0, p - margin), min(1.0, p + margin)


def display_dataframe(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with database column names converted to business labels."""
    display = frame.copy()
    display.columns = humanize_columns(display.columns)
    return display


COUNTRY_ISO3 = {
    "Australia": "AUS", "Austria": "AUT", "Bahrain": "BHR", "Belgium": "BEL", "Brazil": "BRA",
    "Canada": "CAN", "Channel Islands": "", "Cyprus": "CYP", "Czech Republic": "CZE", "Denmark": "DNK",
    "EIRE": "IRL", "European Community": "", "Finland": "FIN", "France": "FRA", "Germany": "DEU",
    "Greece": "GRC", "Hong Kong": "HKG", "Iceland": "ISL", "Israel": "ISR", "Italy": "ITA", "Japan": "JPN",
    "Lebanon": "LBN", "Lithuania": "LTU", "Malta": "MLT", "Netherlands": "NLD", "Norway": "NOR", "Poland": "POL",
    "Portugal": "PRT", "RSA": "ZAF", "Saudi Arabia": "SAU", "Singapore": "SGP", "Spain": "ESP", "Sweden": "SWE",
    "Switzerland": "CHE", "Thailand": "THA", "USA": "USA", "United Arab Emirates": "ARE", "United Kingdom": "GBR",
    "West Indies": "",
}

# High-contrast sequential scales for the dark dashboard theme. The lower
# values start with saturated colours instead of near-white shades, so small
# markets remain visible against both the map and chart backgrounds.
DARK_GRADIENT = ["#172554", "#1d4ed8", "#0891b2", "#22c55e", "#facc15"]
CANCELLATION_GRADIENT = ["#3b0764", "#7e22ce", "#db2777", "#f97316", "#fef08a"]

AREA_COUNTRIES = {
    "Europe": {"Austria", "Belgium", "Channel Islands", "Cyprus", "Czech Republic", "Denmark", "EIRE", "European Community", "Finland", "France", "Germany", "Greece", "Iceland", "Italy", "Lithuania", "Malta", "Netherlands", "Norway", "Poland", "Portugal", "Spain", "Sweden", "Switzerland", "United Kingdom"},
    "EMEA": {"Bahrain", "Israel", "Lebanon", "RSA", "Saudi Arabia", "United Arab Emirates"},
    "Americas": {"Brazil", "Canada", "USA", "West Indies"},
    "Oceania": {"Australia"},
    "Asia-Pacific": {"Hong Kong", "Japan", "Singapore", "Thailand"},
}


def country_area(country: str | None) -> str:
    for area, countries in AREA_COUNTRIES.items():
        if country in countries:
            return area
    return "Other / not classified"


try:
    with connect() as conn:
        bounds = query_df_cached("SELECT min(order_date) AS min_date, max(order_date) AS max_date FROM analytics.fact_order")
        country_options = query_df_cached("SELECT DISTINCT country FROM analytics.fact_order WHERE country IS NOT NULL ORDER BY country")
        year_options = query_df_cached("SELECT DISTINCT extract(year FROM order_date)::int AS year FROM analytics.fact_order ORDER BY year")
except Exception as exc:
    st.error("Could not connect to PostgreSQL. Check DATABASE_URL and run the ingestion pipeline.")
    st.exception(exc)
    st.stop()

min_date = bounds.iloc[0].min_date
max_date = bounds.iloc[0].max_date
area_options = sorted({country_area(country) for country in country_options.country.tolist()})
with st.sidebar:
    st.header("Analysis filters")
    selected_dates = st.date_input("Order date", value=(min_date, max_date), min_value=min_date, max_value=max_date)
    selected_years = st.multiselect("Year", year_options.year.tolist(), default=year_options.year.tolist(), placeholder="All years")
    selected_areas = st.multiselect("Business area", area_options, default=area_options, placeholder="All areas", help="Groups observed countries into Europe, EMEA, Americas, Oceania, Asia-Pacific and other classifications.")
    selected_countries = st.multiselect("Country", country_options.country.tolist(), placeholder="All countries")

start_date, end_date = selected_dates if isinstance(selected_dates, tuple) else (selected_dates, selected_dates)
year_scope_label = "All years" if len(selected_years) == len(year_options) else ", ".join(str(year) for year in selected_years) if selected_years else "All years"
area_scope_label = "All areas" if len(selected_areas) == len(area_options) else ", ".join(selected_areas) if selected_areas else "All areas"
area_countries = [country for country in country_options.country.tolist() if country_area(country) in selected_areas]
country_clause = ""
product_country_clause = ""
year_clause = ""
product_year_clause = ""
params: list = [start_date, end_date]
product_params: list = [start_date, end_date]
if selected_areas and len(selected_areas) < len(area_options):
    country_clause += " AND country = ANY(%s)"
    product_country_clause += " AND o.country = ANY(%s)"
    params.append(area_countries)
    product_params.append(area_countries)
if selected_countries:
    country_clause += " AND country = ANY(%s)"
    product_country_clause += " AND o.country = ANY(%s)"
    params.append(selected_countries)
    product_params.append(selected_countries)
if selected_years and len(selected_years) < len(year_options):
    year_clause = " AND extract(year FROM order_date)::int = ANY(%s)"
    product_year_clause = " AND extract(year FROM o.order_date)::int = ANY(%s)"
    params.append(selected_years)
    product_params.append(selected_years)
where_orders = f"WHERE order_date BETWEEN %s AND %s{country_clause}{year_clause}"

try:
    with connect() as conn:
        kpi = query_df_cached(f"""
            SELECT coalesce(sum(gross_revenue), 0) AS gross_revenue,
                   coalesce(sum(cancellation_value), 0) AS cancellation_value,
                   coalesce(sum(net_revenue), 0) AS net_revenue,
                   count(*) FILTER (WHERE NOT is_cancelled) AS orders,
                   count(DISTINCT customer_id) FILTER (WHERE NOT is_cancelled AND customer_id IS NOT NULL) AS customers,
                   count(DISTINCT customer_id) FILTER (WHERE NOT is_cancelled AND customer_id IN (
                       SELECT customer_id FROM analytics.dim_customer WHERE observed_repeat
                   )) AS observed_repeat_customers,
                   count(*) FILTER (WHERE is_cancelled) AS cancelled_invoices
            FROM analytics.fact_order {where_orders}
        """, tuple(params))
        monthly = query_df_cached(f"""
            WITH monthly_base AS (
                SELECT date_trunc('month', order_date)::date AS month_start,
                       sum(gross_revenue) AS gross_revenue,
                       sum(cancellation_value) AS cancellation_value,
                       sum(net_revenue) AS net_revenue,
                       count(*) FILTER (WHERE NOT is_cancelled) AS orders,
                       count(DISTINCT customer_id) FILTER (WHERE NOT is_cancelled AND customer_id IS NOT NULL) AS customers
                FROM analytics.fact_order {where_orders}
                GROUP BY 1
            ), with_previous AS (
                SELECT *, lag(month_start) OVER (ORDER BY month_start) AS previous_month,
                          lag(net_revenue) OVER (ORDER BY month_start) AS previous_net_revenue
                FROM monthly_base
            )
            SELECT *,
                   gross_revenue / NULLIF(orders, 0) AS gross_average_order_value,
                   net_revenue / NULLIF(orders, 0) AS net_revenue_per_order,
                   cancellation_value / NULLIF(gross_revenue, 0) AS cancellation_rate,
                   CASE WHEN month_start = previous_month + interval '1 month' THEN net_revenue - previous_net_revenue END AS mom_net_revenue_delta,
                   CASE WHEN month_start = previous_month + interval '1 month' THEN (net_revenue - previous_net_revenue) / NULLIF(previous_net_revenue, 0) END AS mom_net_revenue_change
            FROM with_previous
            ORDER BY month_start
        """, tuple(params))
        countries = query_df_cached(f"""
            SELECT coalesce(country, 'Unknown / not recorded') AS country,
                   sum(gross_revenue) AS gross_revenue,
                   sum(cancellation_value) AS cancellation_value,
                   sum(net_revenue) AS net_revenue,
                   count(*) FILTER (WHERE NOT is_cancelled) AS orders,
                   count(DISTINCT customer_id) FILTER (WHERE NOT is_cancelled AND customer_id IS NOT NULL) AS customers,
                   sum(gross_revenue) / NULLIF(count(*) FILTER (WHERE NOT is_cancelled), 0) AS gross_average_order_value,
                   sum(net_revenue) / NULLIF(count(*) FILTER (WHERE NOT is_cancelled), 0) AS net_revenue_per_order,
                   sum(cancellation_value) / NULLIF(sum(gross_revenue), 0) AS cancellation_rate
            FROM analytics.fact_order {where_orders}
            GROUP BY 1 ORDER BY net_revenue DESC
        """, tuple(params))
        country_monthly = query_df_cached(f"""
            SELECT date_trunc('month', order_date)::date AS month_start,
                   coalesce(country, 'Unknown / not recorded') AS country,
                   sum(gross_revenue) AS gross_revenue,
                   sum(cancellation_value) AS cancellation_value,
                   sum(net_revenue) AS net_revenue,
                   count(*) FILTER (WHERE NOT is_cancelled) AS orders,
                   count(DISTINCT customer_id) FILTER (WHERE NOT is_cancelled AND customer_id IS NOT NULL) AS customers,
                   coalesce(sum(sl.cancelled_units), 0) AS cancelled_units,
                   sum(cancellation_value) / NULLIF(sum(gross_revenue), 0) AS cancellation_rate
            FROM analytics.fact_order o
            LEFT JOIN (
                SELECT invoice_no, sum(abs(quantity)) FILTER (WHERE is_cancellation) AS cancelled_units
                FROM clean.sales_line
                WHERE is_valid
                GROUP BY invoice_no
            ) sl USING (invoice_no)
            WHERE o.order_date BETWEEN %s AND %s{country_clause.replace('country', 'o.country')}{year_clause.replace('order_date', 'o.order_date')}
            GROUP BY 1, 2 ORDER BY 1, net_revenue DESC
        """, tuple(params))
        products = query_df_cached(f"""
            SELECT s.stock_code, max(s.description) AS description,
                   sum(s.gross_amount) AS gross_revenue, sum(s.cancellation_amount) AS cancellation_value,
                   sum(s.net_amount) AS net_revenue, sum(s.quantity) AS units,
                   count(DISTINCT s.invoice_no) FILTER (WHERE NOT o.is_cancelled) AS orders
            FROM clean.sales_line s JOIN analytics.fact_order o USING (invoice_no)
            WHERE s.is_valid AND o.order_date BETWEEN %s AND %s{product_country_clause}{product_year_clause}
            GROUP BY s.stock_code ORDER BY net_revenue DESC
        """, tuple(product_params))
        quality = query_df_cached("SELECT check_name, severity, passed, observed_value, expected_value, details, checked_at FROM audit.quality_checks ORDER BY severity DESC, check_name")
        source = query_df_cached("SELECT source_name, extracted_at, row_count, source_sha256 FROM audit.source_metadata ORDER BY extracted_at DESC LIMIT 1")
        cohort = query_df_cached(f"""
            WITH scoped_orders AS (
                SELECT customer_id, date_trunc('month', order_date)::date AS order_month
                FROM analytics.fact_order {where_orders}
                  AND customer_id IS NOT NULL AND NOT is_cancelled
            ), first_orders AS (
                SELECT customer_id, min(order_month) AS cohort_month
                FROM scoped_orders GROUP BY customer_id
            ), monthly_activity AS (
                SELECT DISTINCT customer_id, order_month FROM scoped_orders
            )
            SELECT first_orders.cohort_month,
                   ((extract(year FROM monthly_activity.order_month) - extract(year FROM first_orders.cohort_month)) * 12
                    + extract(month FROM monthly_activity.order_month) - extract(month FROM first_orders.cohort_month))::integer AS months_since_cohort,
                   count(*)::bigint AS active_customers
            FROM first_orders
            JOIN monthly_activity USING (customer_id)
            GROUP BY first_orders.cohort_month, months_since_cohort
            ORDER BY first_orders.cohort_month, months_since_cohort
        """, tuple(params))
        rfm = query_df_cached(f"""
            WITH scoped_orders AS (
                SELECT customer_id, order_date, net_revenue
                FROM analytics.fact_order {where_orders}
                  AND customer_id IS NOT NULL AND NOT is_cancelled
            ), snapshot AS (
                SELECT max(order_date) AS snapshot_date FROM scoped_orders
            )
            SELECT customer_id,
                   (snapshot.snapshot_date - max(order_date))::integer AS recency_days,
                   count(*)::bigint AS frequency_orders,
                   round(sum(net_revenue), 2) AS monetary_net_revenue,
                   min(order_date) AS first_order_date,
                   max(order_date) AS last_order_date
            FROM scoped_orders CROSS JOIN snapshot
            GROUP BY customer_id, snapshot.snapshot_date
            ORDER BY monetary_net_revenue DESC
        """, tuple(params))
except Exception as exc:
    st.error("The selected filters could not be queried. Check the PostgreSQL schema and parameters.")
    st.exception(exc)
    st.stop()

row = kpi.iloc[0]
gross = float(row.gross_revenue)
cancelled = float(row.cancellation_value)
net = float(row.net_revenue)
customers = int(row.customers)
repeat_customers = int(row.observed_repeat_customers)
orders = int(row.orders)
cancelled_invoices = int(row.cancelled_invoices)
cancel_rate = cancelled / gross if gross else 0
repeat_rate = repeat_customers / customers if customers else 0
repeat_low, repeat_high = proportion_ci(repeat_customers, customers)
uk_net = float(countries.loc[countries.country.eq("United Kingdom"), "net_revenue"].iloc[0]) if (countries.country == "United Kingdom").any() else 0
uk_share = uk_net / net if net else 0
peak = monthly.loc[monthly.net_revenue.astype(float).idxmax()] if not monthly.empty else None
peak_label = peak.month_start.strftime("%B %Y") if peak is not None else "the selected period"
gross_average_order_value = gross / orders if orders else 0
market_leader = countries.iloc[0] if not countries.empty else None
market_cancellation_candidates = countries[countries.orders >= 20]
market_cancellation_hotspot = market_cancellation_candidates.sort_values("cancellation_rate", ascending=False).iloc[0] if not market_cancellation_candidates.empty else None
best_growth_month = monthly.dropna(subset=["mom_net_revenue_change"]).sort_values("mom_net_revenue_change", ascending=False).iloc[0] if not monthly.dropna(subset=["mom_net_revenue_change"]).empty else None
products = products.sort_values("net_revenue", ascending=False).reset_index(drop=True)
if not products.empty:
    pareto_base = products[products.net_revenue > 0].copy().reset_index(drop=True)
    pareto_base["cumulative_share"] = pareto_base.net_revenue.cumsum() / pareto_base.net_revenue.sum()
    top20_share = pareto_base.head(20).net_revenue.sum() / pareto_base.net_revenue.sum()
    top_product = products.iloc[0]
    # Avoid ranking tiny-denominator artefacts as operational hotspots.
    cancellation_candidates = products[(products.gross_revenue >= 100) & (products.orders >= 5)].copy()
    cancellation_candidates["cancellation_rate"] = cancellation_candidates.cancellation_value / cancellation_candidates.gross_revenue.where(cancellation_candidates.gross_revenue != 0)
    cancellation_hotspot = cancellation_candidates.sort_values("cancellation_rate", ascending=False).iloc[0] if not cancellation_candidates.empty else None
else:
    pareto_base = pd.DataFrame()
    top20_share = 0.0
    top_product = None
    cancellation_hotspot = None

st.markdown(
    """
    <div class="hero">
      <h1>Retail Analytics</h1>
      <p>Executive and analytical view of Online Retail II commercial performance. Use the filters to move from portfolio-level context to market, product and customer diagnostics without changing the underlying metric definitions.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption("Source: UCI Online Retail II · Local PostgreSQL · Reproducible refresh from the latest ingestion")
st.caption(f"Selected scope: {start_date} to {end_date} · {year_scope_label} · {area_scope_label} · {len(selected_countries) or 'All'} countries")

st.subheader("Executive summary")
st.markdown(f"Within the selected scope, the business records **£{net:,.2f} in net revenue** after **£{cancelled:,.2f} in cancellations**. Cancellations represent **{cancel_rate:.2%} of gross revenue**. The United Kingdom contributes approximately **{uk_share:.1%} of net revenue** in the selected scope.")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Net revenue", f"£{net:,.0f}", help="Gross revenue less the absolute value of cancellations.")
c2.metric("Gross revenue", f"£{gross:,.0f}")
c3.metric("Orders", f"{orders:,}", help="Invoices that are not fully cancelled.")
c4.metric("Customers", f"{customers:,}")
c5.metric("Observed repeat rate", f"{repeat_rate:.1%}", help=f"95% confidence interval: {repeat_low:.1%} to {repeat_high:.1%}.")

ins1, ins2, ins3 = st.columns(3)
with ins1:
    st.markdown(f"<div class='insight'><h4>Operational risk</h4><p>Cancellations represent <b>{cancel_rate:.2%}</b> of gross revenue across <b>{cancelled_invoices:,}</b> invoices. Prioritise a diagnosis by product, country and period.</p></div>", unsafe_allow_html=True)
with ins2:
    st.markdown(f"<div class='insight'><h4>Geographic concentration</h4><p>The United Kingdom contributes <b>{uk_share:.1%}</b> of net revenue. Assess international diversification using comparable metrics and market context.</p></div>", unsafe_allow_html=True)
with ins3:
    peak_value = float(peak.net_revenue) if peak is not None else 0
    st.markdown(f"<div class='insight'><h4>Activity peak</h4><p>The highest monthly result is <b>{peak_label}</b>, with <b>£{peak_value:,.0f}</b> in observed net revenue.</p></div>", unsafe_allow_html=True)

st.subheader("Decisions this analysis can support")
st.markdown("""
- Prioritise an investigation of cancellations by product, country and period.
- Compare markets and months using net revenue, non-cancelled orders and cancellation rate.
- Design a descriptive customer segmentation by cohort and observed purchase frequency.
- Turn cardinality and reconciliation checks into pre-release validations for future dashboards.
""")

st.subheader("Executive conclusions")
if top_product is not None:
    product_followup = (
        f"Among products with at least £100 gross revenue and 5 orders, the current highest observed rate is **{float(cancellation_hotspot.cancellation_rate):.1%}** for **{cancellation_hotspot.stock_code}**."
        if cancellation_hotspot is not None
        else "No product meets the minimum £100 gross revenue and 5-order threshold in this scope."
    )
    st.markdown(f"""
- **Revenue exposure:** cancellations represent **{cancel_rate:.2%}** of gross revenue in the selected scope, making cancellation diagnostics a practical operational priority.
- **Market concentration:** the United Kingdom contributes approximately **{uk_share:.1%}** of net revenue; international comparisons should use consistent revenue, order and cancellation metrics.
- **Product concentration:** the top 20 products account for approximately **{top20_share:.1%}** of positive product net revenue. **{top_product.stock_code}** is the leading product by observed net revenue.
- **Follow-up opportunity:** product-level cancellation rates should be reviewed alongside revenue, because high cancellation percentages can be unstable for low-volume products. {product_followup}
- **Customer signal:** the observed repeat-purchase rate is **{repeat_rate:.1%}**, with a 95% confidence interval from **{repeat_low:.1%} to {repeat_high:.1%}**; this is descriptive evidence, not a churn or retention forecast.
""")
else:
    st.info("No products match the selected filters, so product conclusions are unavailable for this scope.")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Commercial performance", "Products and customers", "Territory map", "Data quality", "Methodology and limitations"])

with tab1:
    st.subheader("Commercial performance")
    st.markdown("A reconciled view of revenue, order economics, cancellation exposure and market concentration for the selected scope. Revenue includes all valid invoices; orders and average order value use non-fully-cancelled invoices.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Gross average order value", f"£{gross_average_order_value:,.0f}", help="Selected-scope gross revenue divided by non-fully-cancelled orders.")
    c2.metric("Cancellation exposure", f"{cancel_rate:.1%}", help="Cancellation value divided by gross revenue.")
    c3.metric("Active markets", f"{len(countries):,}", help="Markets with at least one recorded invoice in the selected scope, including unknown country values.")
    c4.metric("Net revenue per customer", f"£{net / customers:,.0f}" if customers else "n/a", help="Selected-scope net revenue divided by customers with a non-fully-cancelled order.")

    if not monthly.empty:
        st.subheader("Monthly revenue and cancellation trend")
        st.caption("Use the bars to compare gross revenue with the value of cancellations; the line shows the resulting net revenue. The second chart isolates cancellation exposure so large revenue months do not hide operational risk.")
        monthly_chart = go.Figure()
        for column, label, color in [("gross_revenue", "Gross Revenue", "#2f80ed"), ("cancellation_value", "Cancellation Value", "#e76f51")]:
            monthly_chart.add_trace(go.Bar(x=monthly.month_start, y=monthly[column], name=label, marker_color=color, hovertemplate=f"%{{x|%b %Y}}<br>{label}: £%{{y:,.0f}}<extra></extra>"))
        monthly_chart.add_trace(go.Scatter(x=monthly.month_start, y=monthly.net_revenue, name="Net Revenue", mode="lines+markers", line={"color": "#0f766e", "width": 3}, hovertemplate="%{x|%b %Y}<br>Net Revenue: £%{y:,.0f}<extra></extra>"))
        if best_growth_month is not None:
            monthly_chart.add_trace(go.Scatter(x=[best_growth_month.month_start], y=[best_growth_month.net_revenue], name="Strongest MoM change", mode="markers+text", text=[f"+{best_growth_month.mom_net_revenue_change:.1%} MoM"], textposition="top center", marker={"color": "#f4a261", "size": 14, "line": {"color": "#102a43", "width": 2}}, hovertemplate="%{x|%b %Y}<br>Strongest MoM net revenue change: %{text}<extra></extra>"))
        monthly_chart.update_layout(title="Revenue bridge by month", xaxis_title="Month", yaxis_title="£ (GBP)", barmode="group", hovermode="x unified", legend={"orientation": "h", "y": 1.12}, margin={"t": 70})
        st.plotly_chart(monthly_chart, width="stretch")
        if best_growth_month is not None:
            st.caption(f"Highlighted evidence: {best_growth_month.month_start.strftime('%B %Y')} shows the strongest month-on-month net revenue change ({best_growth_month.mom_net_revenue_change:.1%}).")

        cancellation_chart = go.Figure()
        cancellation_chart.add_trace(go.Scatter(x=monthly.month_start, y=monthly.cancellation_rate * 100, mode="lines+markers", name="Cancellation Rate", line={"color": "#e76f51", "width": 3}, hovertemplate="%{x|%b %Y}<br>Cancellation Rate: %{y:.1f}%<extra></extra>"))
        cancellation_chart.update_layout(title="Cancellation exposure by month", xaxis_title="Month", yaxis_title="Cancellation rate (%)", yaxis={"ticksuffix": "%"}, hovermode="x unified", margin={"t": 70})
        st.plotly_chart(cancellation_chart, width="stretch")

        mom_chart_data = monthly.dropna(subset=["mom_net_revenue_delta"]).copy()
        if not mom_chart_data.empty:
            mom_chart_data["direction"] = mom_chart_data.mom_net_revenue_delta.ge(0).map({True: "Increase", False: "Decrease"})
            mom_chart = px.bar(mom_chart_data, x="month_start", y="mom_net_revenue_delta", color="direction", text=mom_chart_data.mom_net_revenue_change.map(lambda value: f"{value:+.1%}"), color_discrete_map={"Increase": "#0f766e", "Decrease": "#e76f51"}, labels={"month_start": "Month", "mom_net_revenue_delta": "Change in Net Revenue (£)", "direction": "Direction"})
            mom_chart.update_traces(hovertemplate="%{x|%b %Y}<br>MoM change: £%{y:,.0f}<br>MoM rate: %{text}<extra></extra>")
            mom_chart.update_layout(title="Month-on-month net revenue change", xaxis_title="Month", yaxis_title="Change in Net Revenue (£)", yaxis={"tickprefix": "£", "tickformat": ",.0f"}, showlegend=False, margin={"t": 70})
            st.plotly_chart(mom_chart, width="stretch")
            st.caption("MoM change is shown as the absolute change in net revenue (£); the labels show the percentage change versus the previous month.")

        monthly_display = monthly[["month_start", "gross_revenue", "cancellation_value", "net_revenue", "orders", "customers", "gross_average_order_value", "net_revenue_per_order", "cancellation_rate", "mom_net_revenue_change"]].copy()
        monthly_display["cancellation_rate"] *= 100
        monthly_display["mom_net_revenue_change"] *= 100
        st.subheader("Monthly performance table")
        st.caption("Currency: £ (GBP). Revenue values are shown as numbers; percentages and counts use their own units.")
        st.dataframe(display_dataframe(monthly_display), width="stretch", hide_index=True, column_config={
            "Gross Revenue": st.column_config.NumberColumn(format="%,.0f"),
            "Cancellation Value": st.column_config.NumberColumn(format="%,.0f"),
            "Net Revenue": st.column_config.NumberColumn(format="%,.0f"),
            "Gross Average Order Value": st.column_config.NumberColumn(format="%,.0f"),
            "Net Revenue Per Order": st.column_config.NumberColumn(format="%,.0f"),
            "Cancellation Rate": st.column_config.NumberColumn(format="%.1f%%"),
            "Mom Net Revenue Change": st.column_config.NumberColumn(format="%.1f%%"),
            "Orders": st.column_config.NumberColumn(format="%d"),
            "Customers": st.column_config.NumberColumn(format="%d"),
        })

    st.subheader("Territorial dashboard")
    st.markdown("Country-level observed performance for the selected date and year scope. The table contains the complete observed metric set; the charts show where revenue concentration and cancellation exposure sit in relation to order volume.")
    top_countries = countries.head(10).sort_values("net_revenue")
    country_chart = px.bar(top_countries, x="net_revenue", y="country", orientation="h", text_auto=".3s", labels={"net_revenue": "Net Revenue (£)", "country": "Market"}, color="net_revenue", color_continuous_scale=DARK_GRADIENT)
    country_chart.update_traces(hovertemplate="%{y}<br>Net Revenue: £%{x:,.0f}<extra></extra>")
    country_chart.update_layout(title="Top markets by net revenue", xaxis_title="Net Revenue (£)", yaxis_title="Market", coloraxis_showscale=False, margin={"t": 70})
    st.plotly_chart(country_chart, width="stretch")
    market_risk = countries[countries.orders >= 20].sort_values("cancellation_rate", ascending=True).tail(10).copy()
    if not market_risk.empty:
        market_risk["highlight"] = market_risk.country.eq(market_cancellation_hotspot.country if market_cancellation_hotspot is not None else "")
        st.caption("The following chart demonstrates the operational follow-up signal. It ranks the ten highest cancellation rates among markets with at least 20 non-fully-cancelled orders; Norway is highlighted when it is the selected-scope maximum.")
        risk_chart = px.bar(market_risk, x="cancellation_rate", y="country", orientation="h", text=market_risk.cancellation_rate.map(lambda value: f"{value:.1%}"), color="highlight", color_discrete_map={True: "#e76f51", False: "#9bb7d4"}, labels={"cancellation_rate": "Cancellation Rate", "country": "Market", "highlight": "Selected maximum"})
        risk_chart.update_traces(hovertemplate="%{y}<br>Cancellation Rate: %{x:.1%}<extra></extra>")
        risk_chart.update_layout(title="Cancellation rate by market", xaxis_title="Cancellation Rate", yaxis_title="Market", xaxis={"tickformat": ".0%"}, showlegend=False, margin={"t": 70})
        st.plotly_chart(risk_chart, width="stretch")
    country_display = countries.copy()
    country_display["cancellation_rate"] *= 100
    territorial_left, territorial_right = st.columns([1.5, 1])
    with territorial_left:
        st.caption("Complete observed country table. Revenue is in £ (GBP); cancellation rate is a percentage.")
        st.caption("Currency: £ (GBP). Revenue values are shown as numbers; cancellation rate is a percentage.")
        st.dataframe(display_dataframe(country_display), width="stretch", hide_index=True, column_config={
        "Gross Revenue": st.column_config.NumberColumn(format="%,.0f"),
        "Cancellation Value": st.column_config.NumberColumn(format="%,.0f"),
        "Net Revenue": st.column_config.NumberColumn(format="%,.0f"),
        "Gross Average Order Value": st.column_config.NumberColumn(format="%,.0f"),
        "Net Revenue Per Order": st.column_config.NumberColumn(format="%,.0f"),
        "Cancellation Rate": st.column_config.NumberColumn(format="%.1f%%"),
        "Orders": st.column_config.NumberColumn(format="%d"),
        "Customers": st.column_config.NumberColumn(format="%d"),
        })
    with territorial_right:
        scatter_data = countries[countries.orders > 0].copy()
        territorial_chart = px.scatter(scatter_data, x="net_revenue", y="cancellation_rate", size="orders", color="customers", hover_name="country", labels={"net_revenue": "Net Revenue (£)", "cancellation_rate": "Cancellation Rate", "orders": "Orders", "customers": "Customers"}, color_continuous_scale=DARK_GRADIENT, size_max=42)
        territorial_chart.update_traces(hovertemplate="%{hovertext}<br>Net Revenue: £%{x:,.0f}<br>Cancellation Rate: %{y:.1%}<br>Orders: %{customdata[0]:,}<br>Customers: %{customdata[1]:,}<extra></extra>", customdata=scatter_data[["orders", "customers"]].to_numpy())
        if market_cancellation_hotspot is not None:
            territorial_chart.add_trace(go.Scatter(x=[market_cancellation_hotspot.net_revenue], y=[market_cancellation_hotspot.cancellation_rate], mode="markers+text", text=[market_cancellation_hotspot.country], textposition="top center", name="Highest rate (20+ orders)", marker={"color": "#e76f51", "size": 18, "line": {"color": "#102a43", "width": 2}}, hovertemplate=f"{market_cancellation_hotspot.country}<br>Cancellation Rate: {market_cancellation_hotspot.cancellation_rate:.1%}<extra></extra>"))
        territorial_chart.update_layout(title="Territorial operating map", xaxis_title="Net Revenue (£)", yaxis_title="Cancellation Rate", yaxis={"tickformat": ".0%"}, margin={"t": 70})
        st.plotly_chart(territorial_chart, width="stretch")

    st.subheader("Commercial decision signals")
    signal_columns = st.columns(3)
    with signal_columns[0]:
        if best_growth_month is not None:
            st.info(f"**Momentum:** {best_growth_month.month_start.strftime('%B %Y')} delivered the strongest month-on-month net revenue change at **{best_growth_month.mom_net_revenue_change:.1%}**. See the highlighted point in **Revenue bridge by month** above; investigate mix and timing before treating this as a recurring trend.")
    with signal_columns[1]:
        if market_leader is not None:
            st.info(f"**Concentration:** {market_leader.country} is the largest market at **£{market_leader.net_revenue:,.0f}** net revenue. Track diversification with comparable cancellation and order economics.")
    with signal_columns[2]:
        if market_cancellation_hotspot is not None:
            st.warning(f"**Operational follow-up:** {market_cancellation_hotspot.country} has the highest cancellation rate among markets with at least 20 orders (**{market_cancellation_hotspot.cancellation_rate:.1%}**). See the highlighted market in **Cancellation rate by market** above; this is a diagnostic priority, not evidence of cause.")

with tab3:
    st.subheader("Territory map")
    st.markdown("Explore the observed geographic footprint over time. Use the progress control to move through monthly snapshots and change the colour gradient to compare revenue, cancellation exposure, order activity or customer reach.")
    if not country_monthly.empty:
        country_monthly["area"] = country_monthly["country"].map(country_area)
        for metric_column in ["gross_revenue", "cancellation_value", "net_revenue", "orders", "customers", "cancelled_units", "cancellation_rate"]:
            country_monthly[metric_column] = pd.to_numeric(country_monthly[metric_column], errors="coerce").fillna(0)
        timeline = sorted(country_monthly.month_start.dropna().unique())
        progress_index = st.slider("Temporal progress", min_value=1, max_value=len(timeline), value=len(timeline), step=1, help="Move from the first observed month to the latest month in the selected scope.")
        selected_map_month = timeline[progress_index - 1]
        st.progress(progress_index / len(timeline), text=f"Observed timeline: {pd.Timestamp(timeline[0]).strftime('%b %Y')} → {pd.Timestamp(selected_map_month).strftime('%b %Y')}")
        map_metric_options = {
            "Net Revenue": "net_revenue",
            "Gross Revenue": "gross_revenue",
            "Cancellation Value": "cancellation_value",
            "Cancellation Rate": "cancellation_rate",
            "Orders": "orders",
            "Customers": "customers",
        }
        map_metric_label = st.selectbox("Observed map metric", list(map_metric_options), index=0, help="Choose the observed country-level variable represented by the colour gradient.")
        map_metric = map_metric_options[map_metric_label]
        map_data = country_monthly[country_monthly.month_start.eq(selected_map_month)].copy()
        map_data["iso3"] = map_data.country.map(COUNTRY_ISO3)
        map_data = map_data[map_data.iso3.notna() & map_data.iso3.ne("")].copy()
        map_hover_data = map_data[["gross_revenue", "cancellation_value", "net_revenue", "orders", "customers"]].to_numpy() if not map_data.empty else None
        map_left, map_right = st.container(), st.container()
        with map_left:
            if not map_data.empty:
                if map_metric == "cancellation_rate":
                    map_data[map_metric] *= 100
                    color_label = "Cancellation Rate (%)"
                    color_format = "%{z:.1f}%"
                elif map_metric in {"net_revenue", "gross_revenue", "cancellation_value"}:
                    color_label = f"{map_metric_label} (£)"
                    color_format = "£%{z:,.0f}"
                else:
                    color_label = map_metric_label
                    color_format = "%{z:,.0f}"
                map_chart = px.choropleth(map_data, locations="iso3", color=map_metric, hover_name="country", locationmode="ISO-3", color_continuous_scale=CANCELLATION_GRADIENT if map_metric == "cancellation_rate" else DARK_GRADIENT, labels={map_metric: color_label}, projection="natural earth")
                map_chart.update_layout(height=640, coloraxis_colorbar_tickformat=".1f" if map_metric == "cancellation_rate" else ",.0f", margin={"t": 70, "l": 0, "r": 0, "b": 0})
                map_chart.update_traces(customdata=map_hover_data, hovertemplate="<b>%{hovertext}</b><br>Selected metric: " + color_format + "<br>Gross Revenue: £%{customdata[0]:,.0f}<br>Cancellation Value: £%{customdata[1]:,.0f}<br>Net Revenue: £%{customdata[2]:,.0f}<br>Orders: %{customdata[3]:,.0f}<br>Customers: %{customdata[4]:,.0f}<extra></extra>")
                map_chart.update_layout(title=f"{map_metric_label} by territory · {pd.Timestamp(selected_map_month).strftime('%B %Y')}", geo={"showframe": False, "showcoastlines": True, "projection_type": "natural earth"}, coloraxis_colorbar_title=color_label, coloraxis_colorbar_tickformat=".1f" if map_metric == "cancellation_rate" else ",.0f", margin={"t": 70})
                st.plotly_chart(map_chart, width="stretch")
            else:
                st.info("No recognised country codes are available for this month.")
        with map_right:
            if map_data.empty:
                selected_total = 0
            elif map_metric == "cancellation_rate":
                selected_total = float(map_data["cancellation_value"].sum() / map_data["gross_revenue"].sum() * 100) if map_data["gross_revenue"].sum() else 0
            else:
                selected_total = float(map_data[map_metric].sum())
            st.metric("Selected month", pd.Timestamp(selected_map_month).strftime("%B %Y"))
            st.metric(f"{map_metric_label} in mapped markets", f"£{selected_total:,.0f}" if map_metric in {"net_revenue", "gross_revenue", "cancellation_value"} else f"{selected_total:,.1f}%" if map_metric == "cancellation_rate" else f"{selected_total:,.0f}")
            map_table = map_data[["country", "area", "gross_revenue", "cancellation_value", "net_revenue", "orders", "customers"]].copy()
            if map_metric == "cancellation_rate":
                map_table[map_metric] = map_data[map_metric]
            map_table = map_table.sort_values(map_metric, ascending=False).head(12)
            st.subheader("Country detail for selected month")
            st.dataframe(display_dataframe(map_table), width="stretch", hide_index=True, column_config={
                "Gross Revenue": st.column_config.NumberColumn(format="£%,.0f"),
                "Cancellation Value": st.column_config.NumberColumn(format="£%,.0f"),
                "Net Revenue": st.column_config.NumberColumn(format="£%,.0f"),
                "Orders": st.column_config.NumberColumn(format="%,.0f"),
                "Customers": st.column_config.NumberColumn(format="%,.0f"),
                "Cancellation Rate": st.column_config.NumberColumn(format="%.1f%%"),
            })
            st.download_button("Download monthly territory data", data=map_data.to_csv(index=False).encode("utf-8"), file_name=f"territory_{selected_map_month}.csv", mime="text/csv")
            st.caption("The gradient uses the selected observed metric. Aggregate or non-standard country labels are retained in the source tables but excluded from the map when no defensible ISO-3 code exists.")
        st.subheader("Animated territory evolution")
        st.markdown("Use the play control to animate the selected observed metric across the available months. The companion line chart keeps the same metric and highlights the most active markets by order volume.")
        animation_metric_label = st.selectbox("Animation metric", ["Cancellation Rate", "Net Revenue", "Gross Revenue", "Orders", "Customers"], index=0, key="animation_metric")
        animation_metric = map_metric_options[animation_metric_label]
        animation_data = country_monthly.copy()
        animation_data["iso3"] = animation_data["country"].map(COUNTRY_ISO3)
        animation_data = animation_data[animation_data["iso3"].notna() & animation_data["iso3"].ne("")].copy()
        animation_data["month_label"] = pd.to_datetime(animation_data["month_start"]).dt.strftime("%b %Y")
        animation_color_label = animation_metric_label
        animation_range = None
        animation_rate_cap = None
        if animation_metric == "cancellation_rate":
            animation_data = animation_data.sort_values(["country", "month_start"]).copy()
            animation_data["cumulative_cancellation_value"] = animation_data.groupby("country")["cancellation_value"].cumsum()
            animation_data["cumulative_gross_revenue"] = animation_data.groupby("country")["gross_revenue"].cumsum()
            animation_data["average_cancellation_rate"] = (100 * animation_data["cumulative_cancellation_value"] / animation_data["cumulative_gross_revenue"].replace(0, pd.NA)).fillna(0)
            animation_data["average_cancellation_rate"] = pd.to_numeric(animation_data["average_cancellation_rate"], errors="coerce").fillna(0.0)
            animation_data[animation_metric] = animation_data[animation_metric] * 100
            animation_color_label = "Cancellation Rate (%)"
            animation_scale = CANCELLATION_GRADIENT
            animation_rate_cap = max(float(animation_data[animation_metric].quantile(0.95)), 1.0)
            animation_range = [0, animation_rate_cap]
        elif animation_metric in {"gross_revenue", "net_revenue"}:
            animation_color_label = f"{animation_metric_label} (£)"
            animation_scale = DARK_GRADIENT
        else:
            animation_scale = DARK_GRADIENT
        if not animation_data.empty:
            animation_range = animation_range or [float(animation_data[animation_metric].min()), float(animation_data[animation_metric].max())]
            animated_map = px.choropleth(animation_data, locations="iso3", color=animation_metric, hover_name="country", animation_frame="month_label", animation_group="iso3", locationmode="ISO-3", color_continuous_scale=animation_scale, labels={animation_metric: animation_color_label}, projection="natural earth", range_color=animation_range)
            animated_map.update_layout(title=f"Animated {animation_metric_label.lower()} by country", height=640, geo={"showframe": False, "showcoastlines": True, "projection_type": "natural earth"}, coloraxis_colorbar_title=animation_color_label, coloraxis_colorbar_tickformat=".1f" if animation_metric == "cancellation_rate" else ",.0f", margin={"t": 70, "l": 0, "r": 0, "b": 0})
            st.plotly_chart(animated_map, width="stretch")
            top_animation_countries = animation_data.groupby("country")["orders"].sum().nlargest(8).index
            animation_line = animation_data[animation_data["country"].isin(top_animation_countries)].copy()
            line_metric = "average_cancellation_rate" if animation_metric == "cancellation_rate" else animation_metric
            line_metric_label = "Cumulative weighted average cancellation rate (%)" if animation_metric == "cancellation_rate" else animation_color_label
            animation_line_chart = px.line(animation_line, x="month_start", y=line_metric, color="country", markers=True, title=f"{line_metric_label} progression in the eight most active markets", labels={line_metric: line_metric_label, "month_start": "Month", "country": "Country"})
            line_layout = {"height": 430, "yaxis_tickformat": ".1f" if animation_metric == "cancellation_rate" else ",.0f", "legend": {"orientation": "h", "y": 1.12}, "margin": {"t": 90, "b": 40}}
            if animation_rate_cap is not None:
                line_layout["yaxis_range"] = [0, animation_rate_cap]
            animation_line_chart.update_layout(**line_layout)
            st.plotly_chart(animation_line_chart, width="stretch")
            cumulative_data = animation_data.sort_values(["country", "month_start"]).copy()
            cumulative_source = "cancelled_units" if animation_metric == "cancellation_rate" else animation_metric
            cumulative_data["cumulative_metric"] = cumulative_data.groupby("country")[cumulative_source].cumsum()
            final_cumulative = cumulative_data.groupby("country")["cumulative_metric"].max().nlargest(20)
            cumulative_data = cumulative_data[cumulative_data["country"].isin(final_cumulative.index)].copy()
            tracked_countries = final_cumulative.index.tolist()
            cumulative_label = "Cumulative cancelled objects" if animation_metric == "cancellation_rate" else f"Cumulative {animation_color_label}"
            cumulative_display_cap = max(float(cumulative_data["cumulative_metric"].quantile(0.95)), 1.0)

            def cumulative_frame_payload(frame_data: pd.DataFrame) -> tuple[list[str], list[float], list[str], list[float]]:
                ranked = frame_data.sort_values("cumulative_metric", ascending=True).reset_index(drop=True)
                rank_by_country = frame_data.sort_values("cumulative_metric", ascending=False).reset_index(drop=True)["country"].reset_index(drop=True)
                rank_lookup = {country: rank for rank, country in enumerate(rank_by_country, start=1)}
                labels = [f"#{rank_lookup[country]} · {country}" for country in ranked["country"]]
                raw_values = ranked["cumulative_metric"].astype(float).tolist()
                values = [min(value, cumulative_display_cap) for value in raw_values]
                value_labels = []
                for value in raw_values:
                    formatted = f"{value:,.0f}" if cumulative_source == "cancelled_units" else f"£{value:,.0f}" if animation_metric in {"gross_revenue", "net_revenue"} else f"{value:,.0f}"
                    value_labels.append(f">{formatted}" if value > cumulative_display_cap else formatted)
                return labels, values, value_labels, raw_values

            def complete_month_rows(frame_month: pd.Timestamp) -> pd.DataFrame:
                observed = (
                    cumulative_data[cumulative_data["month_start"].le(frame_month)]
                    .sort_values(["country", "month_start"])
                    .groupby("country", as_index=False)
                    .tail(1)
                    .set_index("country")
                )
                completed = observed.reindex(tracked_countries)
                completed["country"] = completed.index
                completed["cumulative_metric"] = completed["cumulative_metric"].fillna(0.0)
                return completed.reset_index(drop=True)

            cumulative_months = sorted(cumulative_data["month_start"].dropna().unique())
            initial_rows = complete_month_rows(cumulative_months[0])
            initial_labels, initial_values, initial_text, initial_raw_values = cumulative_frame_payload(initial_rows)
            cumulative_bar = go.Figure()
            cumulative_bar.add_trace(go.Bar(x=initial_values, y=initial_labels, customdata=initial_raw_values, orientation="h", text=initial_text, textposition="outside", marker_color="#22c55e", hovertemplate="%{y}<br>" + cumulative_label + ": %{customdata:,.0f}<extra></extra>"))
            cumulative_frames = []
            cumulative_steps = []
            for frame_month in cumulative_months:
                frame_rows = complete_month_rows(frame_month)
                frame_labels, frame_values, frame_text, frame_raw_values = cumulative_frame_payload(frame_rows)
                frame_name = pd.Timestamp(frame_month).strftime("%b %Y")
                cumulative_frames.append(go.Frame(name=frame_name, data=[go.Bar(x=frame_values, y=frame_labels, customdata=frame_raw_values, orientation="h", text=frame_text, textposition="outside", marker_color="#22c55e", hovertemplate="%{y}<br>" + cumulative_label + ": %{customdata:,.0f}<extra></extra>")], layout=go.Layout(yaxis={"categoryorder": "array", "categoryarray": frame_labels}, title=f"Animated {cumulative_label.lower()} by country · {frame_name}")))
                cumulative_steps.append({"args": [[frame_name], {"frame": {"duration": 650, "redraw": True}, "mode": "immediate", "transition": {"duration": 0}}], "label": frame_name, "method": "animate"})
            cumulative_bar.frames = cumulative_frames
            cumulative_bar.update_layout(
                height=720,
                uirevision="cumulative-territory-animation",
                xaxis={"fixedrange": True, "range": [0, cumulative_display_cap * 1.15]},
                yaxis={"fixedrange": True, "categoryorder": "array", "categoryarray": initial_labels},
                updatemenus=[{"type": "buttons", "showactive": False, "x": 0, "y": 1.08, "xanchor": "left", "yanchor": "top", "buttons": [{"label": "Play", "method": "animate", "args": [None, {"frame": {"duration": 650, "redraw": True}, "fromcurrent": True, "transition": {"duration": 0}}]}, {"label": "Pause", "method": "animate", "args": [[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate", "transition": {"duration": 0}}]}]}],
            )
            cumulative_bar.update_layout(title=f"Animated {cumulative_label.lower()} by country · {pd.Timestamp(cumulative_months[0]).strftime('%b %Y')}", height=720, xaxis={"title": cumulative_label, "range": [0, cumulative_display_cap * 1.15], "tickformat": ",.0f"}, yaxis={"title": "Country ranking", "categoryorder": "array", "categoryarray": initial_labels}, margin={"t": 80, "l": 0, "r": 90, "b": 40}, updatemenus=[{"type": "buttons", "direction": "left", "showactive": False, "x": 1, "y": 1.12, "xanchor": "right", "yanchor": "top", "buttons": [{"label": "Play", "method": "animate", "args": [None, {"frame": {"duration": 650, "redraw": True}, "fromcurrent": True, "transition": {"duration": 250}}]}, {"label": "Pause", "method": "animate", "args": [[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}]}]}], sliders=[{"active": 0, "currentvalue": {"prefix": "Month: "}, "pad": {"t": 45}, "steps": cumulative_steps}])
            cumulative_bar.update_layout(title=f"Animated {cumulative_label.lower()} by country · {pd.Timestamp(cumulative_months[0]).strftime('%b %Y')}")
            st.plotly_chart(cumulative_bar, width="stretch")
            cumulative_caption = "For Cancellation Rate, the bars show cumulative cancelled objects while the companion line chart shows the weighted average observed cancellation rate." if animation_metric == "cancellation_rate" else "The bars show the running cumulative value across observed months."
            st.caption(cumulative_caption + f" Countries are ranked within each month; the display axis is capped at the 95th percentile ({cumulative_display_cap:,.0f}) so a few outliers do not compress the rest. Raw values remain available on hover. The view is limited to the 20 countries with the largest final cumulative value.")
            if animation_metric == "cancellation_rate":
                average_data = animation_data.sort_values(["country", "month_start"]).copy()
                average_display_cap = max(float(average_data["average_cancellation_rate"].quantile(0.95)), 1.0)
                full_period_average = 100 * average_data.groupby("country")["cancellation_value"].sum() / average_data.groupby("country")["gross_revenue"].sum().replace(0, pd.NA)
                average_final = pd.to_numeric(full_period_average, errors="coerce").fillna(0.0).sort_values(ascending=False).head(20)
                average_data = average_data[average_data["country"].isin(average_final.index)].copy()
                average_order = average_final.sort_values(ascending=True).index.tolist()
                average_months = sorted(average_data["month_start"].dropna().unique())
                average_grid = pd.MultiIndex.from_product([average_final.index.tolist(), average_months], names=["country", "month_start"]).to_frame(index=False)
                average_data = average_grid.merge(average_data, on=["country", "month_start"], how="left")
                average_data = average_data.sort_values(["country", "month_start"])
                average_data["average_cancellation_rate"] = average_data.groupby("country")["average_cancellation_rate"].ffill().fillna(0.0)
                average_data["month_label"] = pd.to_datetime(average_data["month_start"]).dt.strftime("%b %Y")
                average_data["display_average_cancellation_rate"] = average_data["average_cancellation_rate"].clip(upper=average_display_cap)
                average_data["average_rate_label"] = average_data.apply(lambda row: f">{row['average_cancellation_rate']:.1f}%" if row["average_cancellation_rate"] > average_display_cap else f"{row['average_cancellation_rate']:.1f}%", axis=1)
                average_bar = px.bar(average_data, x="display_average_cancellation_rate", y="country", orientation="h", text="average_rate_label", custom_data=["average_cancellation_rate"], animation_frame="month_label", animation_group="country", color="display_average_cancellation_rate", color_continuous_scale=CANCELLATION_GRADIENT, labels={"display_average_cancellation_rate": "Weighted average cancellation rate (%)", "country": "Country"}, range_x=[0, average_display_cap * 1.15], category_orders={"country": average_order}, title="Animated weighted average cancellation rate by country")
                average_bar.update_traces(textposition="outside", cliponaxis=False, hovertemplate="%{y}<br>Weighted average cancellation rate: %{customdata[0]:.1f}%<extra></extra>")
                average_bar.update_layout(height=720, coloraxis_colorbar_title="Average cancellation rate (%)", coloraxis_colorbar_tickformat=".1f", xaxis={"fixedrange": True, "title": "Weighted average cancellation rate (%)", "range": [0, average_display_cap * 1.15]}, yaxis={"fixedrange": True, "title": "Country", "categoryorder": "array", "categoryarray": average_order}, margin={"t": 80, "l": 0, "r": 0, "b": 40}, updatemenus=[{"type": "buttons", "direction": "left", "showactive": False, "x": 1, "y": 1.12, "xanchor": "right", "yanchor": "top", "buttons": [{"label": "Play", "method": "animate", "args": [None, {"frame": {"duration": 650, "redraw": True}, "fromcurrent": True, "transition": {"duration": 250}}]}, {"label": "Pause", "method": "animate", "args": [[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}]}]}])
                st.plotly_chart(average_bar, width="stretch")
                st.caption(f"Countries are selected and ranked by the full-period weighted average: total cancellation value divided by total gross revenue. Each animated frame then shows the cumulative weighted average through that month. The display axis is capped at the 95th percentile ({average_display_cap:.1f}%) for readability; raw values remain available on hover. It is not the arithmetic mean of monthly percentages.")
            cap_note = f" Cancellation-rate colour and line scales are capped at the 95th percentile ({animation_rate_cap:.1f}%) for readability; raw values remain available in the underlying table." if animation_rate_cap is not None else ""
            st.caption("Animation is descriptive: it shows observed monthly variation, not causal impact. The map excludes country labels without a defensible ISO-3 code." + cap_note)
    else:
        st.info("No monthly territorial observations are available for the selected scope.")

with tab2:
    st.subheader("Product Pareto")
    st.markdown(f"The Pareto view ranks the top 20 products by net revenue and overlays their cumulative share of positive product revenue. In the selected scope, these products represent approximately **{top20_share:.1%}** of positive product net revenue.")
    if not products.empty:
        pareto = pareto_base.head(20).copy()
        pareto["stock_code"] = pareto["stock_code"].astype(str)
        max_cumulative_share = float(pareto.cumulative_share.max() * 100) if not pareto.empty else 1.0
        pareto_chart = go.Figure()
        pareto_chart.add_trace(go.Bar(x=pareto.stock_code, y=pareto.net_revenue, name="Net revenue", marker_color="#2f80ed", hovertemplate="%{x}<br>Net revenue: £%{y:,.0f}<extra></extra>"))
        pareto_chart.add_trace(go.Scatter(x=pareto.stock_code, y=pareto.cumulative_share * 100, name="Cumulative share", mode="lines+markers", line={"color": "#e76f51", "width": 3}, yaxis="y2", hovertemplate="%{x}<br>Cumulative share: %{y:.1f}%<extra></extra>"))
        pareto_chart.update_layout(title="Top 20 products by net revenue and cumulative share", yaxis={"title": "Net revenue (GBP)"}, yaxis2={"title": "Cumulative share of positive product revenue (%)", "overlaying": "y", "side": "right", "range": [0, max(1, max_cumulative_share * 1.15)]}, xaxis={"title": "Stock code", "type": "category", "categoryorder": "array", "categoryarray": pareto.stock_code.tolist(), "tickangle": -45}, legend={"orientation": "h", "y": 1.12}, margin={"t": 70, "b": 110}, hovermode="x unified")
        st.plotly_chart(pareto_chart, width="stretch")
        product_display = pareto_base.head(20)[["stock_code", "description", "net_revenue", "gross_revenue", "cancellation_value", "units", "orders", "cumulative_share"]].copy()
        product_display["cancellation_rate"] = product_display.cancellation_value / product_display.gross_revenue.where(product_display.gross_revenue != 0)
        product_display["cumulative_share"] *= 100
        product_display["cancellation_rate"] *= 100
        st.caption("Currency: GBP. Revenue values are shown with the currency defined above the table.")
        st.dataframe(display_dataframe(product_display), width="stretch", hide_index=True, column_config={
            "Net Revenue": st.column_config.NumberColumn(format="£%.2f"),
            "Gross Revenue": st.column_config.NumberColumn(format="£%.2f"),
            "Cancellation Value": st.column_config.NumberColumn(format="£%.2f"),
            "Cumulative Share": st.column_config.NumberColumn(format="%.1f%%"),
            "Cancellation Rate": st.column_config.NumberColumn(format="%.1f%%"),
            "Units": st.column_config.NumberColumn(format="%.0f"),
            "Orders": st.column_config.NumberColumn(format="%d"),
        })
    product_diagnostics = products[(products.gross_revenue > 0) & (products.orders > 0)].copy()
    if not product_diagnostics.empty:
        product_diagnostics["cancellation_rate"] = product_diagnostics.cancellation_value / product_diagnostics.gross_revenue
        product_diagnostics = product_diagnostics.sort_values("gross_revenue", ascending=False).head(75)
        st.subheader("Product economics diagnostic")
        st.caption("Scope: the 75 highest-grossing products. The executive hotspot uses a minimum denominator of £100 gross revenue and 5 orders.")
        st.caption("Each point is a product. Revenue scale and cancellation rate are shown together; point size represents non-fully-cancelled orders. Use this to separate high-value products from high-rate, low-volume outliers. The executive hotspot uses a minimum denominator of £100 gross revenue and 5 orders.")
        product_chart = px.scatter(product_diagnostics, x="gross_revenue", y="cancellation_rate", size="orders", color="net_revenue", hover_name="description", hover_data={"stock_code": True, "orders": True, "cancellation_value": ":,.0f", "gross_revenue": ":,.0f", "cancellation_rate": ":.1%"}, labels={"gross_revenue": "Gross Revenue (£)", "cancellation_rate": "Cancellation Rate", "net_revenue": "Net Revenue (£)", "orders": "Orders"}, color_continuous_scale=DARK_GRADIENT, size_max=36)
        product_chart.update_layout(title="Product value versus cancellation exposure", xaxis_title="Gross Revenue (£)", yaxis_title="Cancellation Rate", yaxis={"tickformat": ".0%"}, margin={"t": 70})
        st.plotly_chart(product_chart, width="stretch")

    st.subheader("Descriptive RFM profile")
    st.markdown("RFM inputs provide a transparent customer segmentation starting point: recency since last non-cancelled order, observed order frequency and observed net revenue from non-cancelled orders. They are descriptive and are not a churn or lifetime-value model.")
    if not rfm.empty:
        rfm_recency_q = tuple(rfm.recency_days.quantile([1 / 3, 2 / 3]).tolist())
        rfm_frequency_q = tuple(rfm.frequency_orders.quantile([1 / 3, 2 / 3]).tolist())
        rfm["monetary_net_revenue"] = rfm["monetary_net_revenue"].astype(float)
        rfm_monetary_q = tuple(rfm.monetary_net_revenue.quantile([1 / 3, 2 / 3]).tolist())
        rfm["recency_band"] = rfm.recency_days.apply(lambda value: {1: "High", 2: "Medium", 3: "Low"}[4 - rfm_band(value, rfm_recency_q)])
        rfm["frequency_band"] = rfm.frequency_orders.apply(lambda value: {1: "Low", 2: "Medium", 3: "High"}[rfm_band(value, rfm_frequency_q)])
        rfm["monetary_band"] = rfm.monetary_net_revenue.apply(lambda value: {1: "Low", 2: "Medium", 3: "High"}[rfm_band(value, rfm_monetary_q)])
        rfm["customer_profile"] = rfm["monetary_band"] + " value / " + rfm["frequency_band"] + " frequency"
        r1, r2, r3 = st.columns(3)
        r1.metric("Median recency", f"{rfm.recency_days.median():.0f} days")
        r2.metric("Median frequency", f"{rfm.frequency_orders.median():.0f} orders")
        r3.metric("Median monetary value", f"£{rfm.monetary_net_revenue.median():,.0f}")
        rfm_summary = rfm.groupby("customer_profile", as_index=False).agg(customers=("customer_id", "nunique"), net_revenue=("monetary_net_revenue", "sum"), median_recency_days=("recency_days", "median"), median_orders=("frequency_orders", "median")).sort_values("net_revenue", ascending=False)
        rfm_chart = px.bar(rfm_summary.sort_values("customers"), x="customers", y="customer_profile", orientation="h", text="customers", color="net_revenue", color_continuous_scale=DARK_GRADIENT, labels={"customers": "Customers", "customer_profile": "Descriptive profile", "net_revenue": "Net Revenue (£)"})
        rfm_chart.update_layout(title="Customer profile distribution", xaxis_title="Customers", yaxis_title="Descriptive profile", coloraxis_colorbar_title="Net Revenue (£)", margin={"t": 70})
        st.plotly_chart(rfm_chart, width="stretch")
        st.caption("RFM bands are relative descriptive bands across all scoped customers, not a predictive score or churn model. Monetary value covers non-cancelled orders only and is reported in £ (GBP).")
        st.dataframe(display_dataframe(rfm_summary), width="stretch", hide_index=True, column_config={"Net Revenue": st.column_config.NumberColumn(format="%,.0f"), "Median Recency Days": st.column_config.NumberColumn(format="%.0f"), "Median Orders": st.column_config.NumberColumn(format="%.0f")})
        st.dataframe(display_dataframe(rfm[["customer_id", "recency_days", "frequency_orders", "monetary_net_revenue", "last_order_date"]].head(20)), width="stretch", hide_index=True)
    st.subheader("Observed repeat purchase and cohorts")
    st.markdown("Each cohort is grouped by the month of a customer's first non-cancelled purchase and shows active customers in subsequent months. This is a descriptive view, not a causal estimate of retention.")
    if not cohort.empty:
        pivot = cohort.pivot(index="cohort_month", columns="months_since_cohort", values="active_customers")
        cohort_chart = px.imshow(pivot, aspect="auto", color_continuous_scale=DARK_GRADIENT, labels={"x": "Months since first purchase", "y": "Cohort", "color": "Active customers"})
        st.plotly_chart(cohort_chart, width="stretch")

with tab4:
    st.subheader("Quality checks")
    error_checks = quality[quality.severity.eq("error")]
    warning_checks = quality[quality.severity.eq("warning")]
    q1, q2, q3 = st.columns(3)
    q1.metric("Critical checks", f"{len(error_checks)}")
    q2.metric("Critical checks passed", f"{int(error_checks.passed.sum())}/{len(error_checks)}")
    q3.metric("Warnings", f"{len(warning_checks)}")
    quality_score = quality[quality.severity.eq("error")].passed.mean() if not error_checks.empty else 1.0
    st.progress(float(quality_score), text=f"Critical quality score: {quality_score:.0%}")
    display_quality = quality[["check_name", "severity", "passed", "observed_value", "expected_value", "details"]].copy()
    st.dataframe(display_dataframe(display_quality), width="stretch", hide_index=True)
    st.info("The five negative-price rows are retained as invalid rows in clean and excluded from analytical marts.")

with tab5:
    st.subheader("Metric definitions")
    st.markdown("""
    - **Gross revenue:** `quantity × unit_price` from valid, non-cancelled lines with positive quantity.
    - **Cancellations:** absolute value of lines whose `InvoiceNo` starts with `C`.
    - **Net revenue:** gross revenue less cancellation value.
    - **Order:** an invoice aggregated by `InvoiceNo` that is not fully cancelled; mixed invoices retain valid lines.
    - **Customer:** a non-null `Customer ID` with at least one non-fully-cancelled order.
    - **Observed repeat purchase:** a customer with at least two non-fully-cancelled orders in the available window.
    - **Confidence interval:** a 95% normal-approximation interval for the displayed repeat-purchase proportion; it is uncertainty around this sample statistic, not a forecast.
    """)
    st.subheader("What this analysis should not be used to conclude")
    st.markdown("The dataset does not contain costs, margin, advertising spend, sessions, impressions, complete stock data or cancellation reasons. Therefore, margin, CAC and real churn are not calculated. Invoice date does not necessarily represent payment, shipment or delivery; results describe this dataset and should not be automatically extrapolated to the wider market.")
    if not source.empty:
        st.subheader("Source traceability")
        source_row = source.iloc[0]
        st.code(f"Source: {source_row.source_name}\nRows: {int(source_row.row_count):,}\nExtracted: {source_row.extracted_at}\nSHA-256: {source_row.source_sha256}")

st.divider()
st.caption("Reproducible portfolio project · descriptive metrics · no claim of company use or demonstrated commercial impact")
