import logging
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

class Warehouse_loader:

    def __init__(
            self,
            user: str,
            password: str,
            host: str,
            port: str,
            database: str,
            schema: str = "space_weather"
    ) -> None:

        logging.info("Criando instância do carregador de dados.")

        self.user = user
        self.password = password
        self.host = host
        self.port = port
        self.database = database
        self.schema = schema

        self.data = pd.DataFrame()

        self.engine = create_engine(
                    f"postgresql+psycopg2://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
                )

        logging.info("Instância criada.")

    def _create_self_engine(self) -> None:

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
            if_exists=if_exists,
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

        self._create_self_engine()

        for table in tables_names:
            logging.info(f"Iniciando carregamento de dados na tabela {table}.")

            file_path = Path(input_dir) / f"{table}.parquet"

            self.read_data_from_parquet(file_path)

            self.load_data_to_postgres(
                table_name=table
            )

        self.close_engine()

        logging.info("Pipeline de carregamento concluído com sucesso.")