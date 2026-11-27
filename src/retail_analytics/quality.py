from .db import connect

def run_quality_checks() -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT check_name, severity, passed, observed_value, expected_value, details FROM audit.quality_checks ORDER BY check_name").fetchall()
    return [dict(row) for row in rows]

def assert_quality() -> None:
    failures = [r for r in run_quality_checks() if not r["passed"] and r["severity"] == "error"]
    if failures:
        raise AssertionError("Quality failures: " + "; ".join(r["check_name"] for r in failures))
