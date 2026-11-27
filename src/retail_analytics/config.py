from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "")
    admin_database_url: str = os.getenv("POSTGRES_ADMIN_URL", "")
    download_url: str = os.getenv("UCI_DOWNLOAD_URL", "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip")
    data_dir: Path = ROOT / os.getenv("DATA_DIR", "data/raw")

settings = Settings()
