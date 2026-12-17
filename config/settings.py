import os
from pathlib import Path
from dotenv import load_dotenv
from dataclasses import dataclass

# Resolve a raiz do projeto a partir da localização deste arquivo (ex.: /config/settings.py)
BASE_DIR = Path(__file__).resolve().parent.parent

ENV_PATH = BASE_DIR / ".env"
load_dotenv(ENV_PATH)

# Diretórios padrão da arquitetura em camadas e scripts SQL do projeto
BRONZE_DATA_DIR = BASE_DIR / "data" / "bronze"
SILVER_DATA_DIR = BASE_DIR / "data" / "silver"
SQL_DIR = BASE_DIR / "sql"


@dataclass(frozen=True)
class Settings:
    """Configurações imutáveis da aplicação carregadas a partir do ambiente."""

    api_key: str
    user: str
    password: str
    host: str
    port: int
    # Endpoint principal da NASA DONKI API; alternativa CCMC mantida como referência
    base_url: str = "https://api.nasa.gov/DONKI"            # Pode ser "https://ccmc.gsfc.nasa.gov/DONKI-API/get"
    database: str = "gold_space_weather"
    bronze_dir: Path = BRONZE_DATA_DIR
    silver_dir: Path = SILVER_DATA_DIR
    sql_dir: Path = SQL_DIR


def load_settings() -> Settings:
    """Valida e carrega as variáveis de ambiente obrigatórias para o pipeline."""
    required_vars = [
        "NASA_API_KEY",
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
        "DB_PORT",
    ]

    # Falha cedo caso alguma credencial ou parâmetro essencial não esteja configurado
    missing_vars = [var for var in required_vars if not os.getenv(var)]

    if missing_vars:
        raise ValueError(f"Variáveis de ambiente não definidas: {', '.join(missing_vars)}.")

    raw_port = os.getenv("DB_PORT", "").strip()
    try:
        port = int(raw_port)
    except ValueError as exc:
        raise ValueError(f"DB_PORT deve ser um número inteiro válido, recebido: {raw_port!r}.") from exc

    if not (1 <= port <= 65535):
        raise ValueError(f"DB_PORT fora do intervalo válido (1-65535): {port}.")

    return Settings(
        api_key=os.environ["NASA_API_KEY"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=port,      
    )