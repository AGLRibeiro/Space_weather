import os
from pathlib import Path
from dotenv import load_dotenv
from dataclasses import dataclass


BASE_DIR = Path(__file__).resolve().parent.parent

ENV_DIR = BASE_DIR / ".env"

load_dotenv(ENV_DIR)

BRONZE_DATA_DIR = BASE_DIR / "data" / "bronze"
SILVER_DATA_DIR = BASE_DIR / "data" / "silver"

SQL_DIR = BASE_DIR / "sql"

@dataclass(frozen=True)
class Settings:
    api_key: str
    user: str
    password: str
    host: str
    port: str
    base_url: str = "https://api.nasa.gov/DONKI"            # Pode ser "https://ccmc.gsfc.nasa.gov/DONKI-API/get"
    database: str = "gold_space_weather"
    bronze_dir: Path = Path(BRONZE_DATA_DIR)
    silver_dir: Path = Path(SILVER_DATA_DIR)
    sql_dir: Path = Path(SQL_DIR)

def load_settings() -> Settings:

    required_vars = [
        "NASA_API_KEY",
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
        "DB_PORT"
    ]

    missing_vars = [
        var for var in required_vars 
        if not os.getenv(var)
    ]

    if missing_vars:
        raise ValueError(
            f"Variáveis de ambientes não definidas: {','.join(missing_vars)}"
            )

    return Settings(
        api_key=os.getenv("NASA_API_KEY"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),      
    )