import json
from retail_analytics.db import connect
from retail_analytics.quality import run_quality_checks

def main():
    with connect() as conn:
        metrics = conn.execute("SELECT * FROM analytics.v_kpi_summary").fetchone()
        row_counts = conn.execute("SELECT schemaname AS table_schema, relname AS table_name, n_live_tup::bigint AS estimated_rows FROM pg_stat_user_tables WHERE schemaname IN ('raw','clean','analytics') ORDER BY 1,2").fetchall()
    checks = run_quality_checks()
    result = {"metrics": dict(metrics), "row_counts": [dict(r) for r in row_counts], "quality": checks}
    print(json.dumps(result, default=str, indent=2, ensure_ascii=False))
    if any(not c["passed"] and c["severity"] == "error" for c in checks): raise SystemExit(1)

if __name__ == "__main__": main()
