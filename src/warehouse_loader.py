import logging
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine, URL, text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

class Warehouse:

    def __init__(
            self,
            user: str,
            password: str,
            host: str,
            port: str,
            database: str,
            schema: str
    ) -> None:

        logging.info("Criando instância do carregador de dados.")

        self.user = user
        self.password = password
        self.host = host
        self.port = port
        self.database = database
        self.schema = schema

        self.data = pd.DataFrame()

        connection_url = URL.create(
            drivername="postgresql+psycopg",
            username=self.user,
            password=self.password,
            host=self.host,
            port=int(self.port),
            database=self.database
        )

        self.engine = create_engine(connection_url)

        logging.info("Instância criada.")

    def create_self_engine(self) -> None:

        logging.info("Verificando se existe instância da engine.")

        if not self.engine:
            self.engine = create_engine(
                                f"postgresql+psycopg2://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
                            )

        logging.info("Engine existe.")

    def close_engine(self) -> None:

        logging.info("Encerrando engine.")

        if self.engine:
            self.engine.dispose()

        logging.info("Engine descartada.")



    def _load_data_to_postgres(
            self,
            table_name: str,
            if_exists: str = "append"
    ) -> None:

        logging.info(f"Carregando dados na tabela {self.schema}.{table_name}.")

        self.data.to_sql(
            name=table_name,
            schema=self.schema,
            con=self.engine,
            if_exists="append",
            index=False
        )

        logging.info(f"Dados carregados na tabela {self.schema}.{table_name} com sucesso.")

    def _read_data_from_parquet(
            self,
            file_path: str
    ) -> pd.DataFrame:

        logging.info(f"Lendo dados do arquivo {file_path}.")

        self.data = pd.read_parquet(file_path)

        logging.info(f"Dados lidos do arquivo {file_path} com sucesso.")

    def run_load_pipeline(
            self,
            input_dir: Path | str,
            tables_names: list[str]
    ) -> None:

        logging.info("Iniciando pipeline de carregamento.")

        for table in tables_names:
            logging.info(f"Iniciando carregamento de dados na tabela {table}.")

            file_path = Path(input_dir) / f"{table}.parquet"

            self._read_data_from_parquet(file_path)

            self._load_data_to_postgres(
                table_name=table
            )

        logging.info("Pipeline de carregamento concluído com sucesso.")

    def execute(
            self,
            query: str) -> None:

        logging.info("Executando a query.")
        
        with self.engine.begin() as conn:
            conn.execute(text(query))

        logging.info("Query executada com sucesso.")