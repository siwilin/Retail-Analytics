from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from .config import settings

def connect(url: str | None = None):
    target = url or settings.database_url
    if not target:
        raise RuntimeError("DATABASE_URL is not configured. Copy .env.example to .env and set a local credential.")
    return psycopg.connect(target, row_factory=dict_row)

def execute_sql_file(conn, path: Path) -> None:
    conn.execute(path.read_text(encoding="utf-8"))
    conn.commit()
