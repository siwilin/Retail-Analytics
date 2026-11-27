import os
import psycopg
from dotenv import load_dotenv
load_dotenv()

def main():
    url = os.getenv("POSTGRES_ADMIN_URL")
    if not url:
        raise SystemExit("Define POSTGRES_ADMIN_URL en .env con un usuario administrador local.")
    db_url = os.getenv("DATABASE_URL", "postgresql://retail_analytics:change_me@localhost:5432/retail_analytics")
    db_name = db_url.rsplit("/", 1)[-1].split("?", 1)[0]
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'retail_analytics') THEN CREATE ROLE retail_analytics LOGIN PASSWORD 'change_me'; END IF; END $$;")
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (db_name,)).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{db_name}" OWNER retail_analytics')
    print(f"Database {db_name} and role retail_analytics are ready. Update the PostgreSQL password and .env.")

if __name__ == "__main__": main()
