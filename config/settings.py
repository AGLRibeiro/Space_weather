import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

ENV_DIR = BASE_DIR / ".env"

load_dotenv(ENV_DIR)

API_KEY = os.getenv("API_KEY")
USER = os.getenv("USER")
PASSWORD = os.getenv("PASSWORD")
HOST = os.getenv("HOST")
PORT = os.getenv("PORT")
PATH_API = os.getenv("PATH_API")

BRONZE_DATA_DIR = BASE_DIR / "data" / "bronze"
SILVER_DATA_DIR = BASE_DIR / "data" / "silver"
GOLD_DATA_DIR = BASE_DIR / "data" / "gold"

SQL_DIR = BASE_DIR / "sql"

PATHS_AND_KEYS = {
    "API_KEY": API_KEY,
    "USER": USER,
    "PASSWORD": PASSWORD,
    "HOST": HOST,
    "PORT": PORT,
    "PATH_API": PATH_API,
    "BRONZE_DATA_DIR": BRONZE_DATA_DIR,
    "SILVER_DATA_DIR": SILVER_DATA_DIR,
    "GOLD_DATA_DIR": GOLD_DATA_DIR,
    "SQL_DIR": SQL_DIR
}