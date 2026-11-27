import os
import psycopg
from psycopg import sql
from dotenv import load_dotenv
load_dotenv()

def main():
    url = os.getenv("POSTGRES_ADMIN_URL")
    if not url:
        raise SystemExit("Define POSTGRES_ADMIN_URL en .env con un usuario administrador local.")
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise SystemExit("Define DATABASE_URL en .env para la base retail_analytics local.")
    db_password = os.getenv("RETAIL_ANALYTICS_DB_PASSWORD")
    if not db_password:
        raise SystemExit("Define RETAIL_ANALYTICS_DB_PASSWORD en .env; no se usa una contraseña por defecto.")
    db_name = db_url.rsplit("/", 1)[-1].split("?", 1)[0]
    with psycopg.connect(url, autocommit=True) as conn:
        role_exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = 'retail_analytics'").fetchone()
        if not role_exists:
            conn.execute("CREATE ROLE retail_analytics LOGIN PASSWORD %s", (db_password,))
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (db_name,)).fetchone()
        if not exists:
            conn.execute(sql.SQL("CREATE DATABASE {} OWNER retail_analytics").format(sql.Identifier(db_name)))
    print(f"Database {db_name} and role retail_analytics are ready. Update the PostgreSQL password and .env.")

if __name__ == "__main__": main()
