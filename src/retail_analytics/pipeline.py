from pathlib import Path
from .config import ROOT
from .db import connect, execute_sql_file
from .ingest import download_source, load_raw
from .quality import assert_quality

def run() -> int:
    sql_dir = ROOT / "sql"
    with connect() as conn:
        execute_sql_file(conn, sql_dir / "001_create_schemas.sql")
        execute_sql_file(conn, sql_dir / "002_create_tables.sql")
    workbook, extracted_at, source_sha256 = download_source()
    count = load_raw(workbook, extracted_at, source_sha256)
    with connect() as conn:
        execute_sql_file(conn, sql_dir / "003_transform.sql")
        execute_sql_file(conn, sql_dir / "004_quality.sql")
        execute_sql_file(conn, sql_dir / "005_metrics.sql")
        execute_sql_file(conn, sql_dir / "006_analytical_views.sql")
    assert_quality()
    return count
