from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import zipfile
import hashlib
import urllib.request
import pandas as pd
from .config import settings
from .db import connect

EXPECTED = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"]

def download_source() -> tuple[Path, datetime, str]:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    zip_path = settings.data_dir / "online-retail-ii.zip"
    if zip_path.exists():
        payload = zip_path.read_bytes()
    else:
        with urllib.request.urlopen(settings.download_url, timeout=120) as response:
            payload = response.read()
        zip_path.write_bytes(payload)
    source_sha256 = hashlib.sha256(payload).hexdigest()
    extracted = settings.data_dir / "Online Retail II.xlsx"
    with zipfile.ZipFile(BytesIO(payload)) as archive:
        workbook = next(name for name in archive.namelist() if name.lower().endswith((".xlsx", ".xls")))
        extracted.write_bytes(archive.read(workbook))
    return extracted, datetime.now(timezone.utc), source_sha256

def load_raw(path: Path, extracted_at: datetime, source_sha256: str) -> int:
    frames = pd.read_excel(path, sheet_name=None, engine="openpyxl")
    full = pd.concat(frames.values(), ignore_index=True)
    missing = [c for c in EXPECTED if c not in full.columns]
    if missing:
        raise ValueError(f"Unexpected columns; missing: {missing}")
    full = full[EXPECTED].copy()
    full.columns = ["invoice_no", "stock_code", "description", "quantity", "invoice_date", "unit_price", "customer_id", "country"]
    for column in ("invoice_no", "stock_code", "customer_id"):
        full[column] = full[column].astype("string").str.replace(r"\.0$", "", regex=True)
    full["source_row_number"] = range(1, len(full) + 1)
    full["extracted_at"] = extracted_at
    with connect() as conn:
        with conn.cursor() as cur:
            previous = cur.execute("SELECT source_sha256 FROM audit.source_metadata ORDER BY extracted_at DESC LIMIT 1").fetchone()
            if previous and previous["source_sha256"] != source_sha256:
                raise RuntimeError("The UCI source changed SHA-256 since the last load; review the version before continuing.")
            cur.execute("TRUNCATE clean.sales_line, raw.online_retail_ii RESTART IDENTITY")
            with cur.copy("COPY raw.online_retail_ii (invoice_no, stock_code, description, quantity, invoice_date, unit_price, customer_id, country, source_row_number, extracted_at) FROM STDIN") as copy:
                for row in full.itertuples(index=False, name=None):
                    copy.write_row(tuple(None if pd.isna(v) else v for v in row))
            cur.execute("INSERT INTO audit.source_metadata (source_name, source_url, license, extracted_at, row_count, source_sha256) VALUES (%s,%s,%s,%s,%s,%s)", ("UCI Online Retail II", settings.download_url, "CC BY 4.0", extracted_at, len(full), source_sha256))
        conn.commit()
    return len(full)
