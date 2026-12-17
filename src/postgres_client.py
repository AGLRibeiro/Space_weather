import logging
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine, URL, text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


class PostgresClient:
    """Gerencia a conexão e o carregamento de dados tabulares no PostgreSQL."""

    def __init__(
            self,
            user: str,
            password: str,
            host: str,
            port: int,
            database: str,
            schema: str
    ) -> None:
        logging.info("Criando instância do carregador de dados.")

        connection_url = URL.create(
            drivername="postgresql+psycopg",
            username=user,
            password=password,
            host=host,
            port=port,
            database=database
        )

        self.engine = create_engine(connection_url)
        self.schema = schema
        logging.info("Instância criada.")

    def close_engine(self) -> None:
        """Encerra o pool de conexões da engine para evitar sockets abertos ao fim do job."""
        logging.info("Encerrando engine.")
        # dispose() libera o pool de conexões ativas ao finalizar o pipeline
        if self.engine is not None:
            self.engine.dispose()

        logging.info("Engine descartada.")

    def _load_data_to_postgres(self, df: pd.DataFrame, table_name: str, if_exists: str = "append") -> None:
        """Carrega um DataFrame na tabela de destino respeitando o schema configurado."""
        logging.info("Carregando dados na tabela %s.%s.", self.schema, table_name)

        # index=False impede que o índice do pandas vire uma coluna indesejada no banco;
        # if_exists="append" insere sobre a estrutura já preparada no schema de destino
        df.to_sql(
            name=table_name,
            schema=self.schema,
            con=self.engine,
            if_exists=if_exists,
            index=False
        )
        logging.info("Dados carregados na tabela %s.%s com sucesso.", self.schema, table_name)

    def _read_data_from_parquet(self, file_path: Path | str) -> pd.DataFrame:
        """Lê um arquivo Parquet do disco e retorna um DataFrame pronto para carga."""
        logging.info("Lendo dados do arquivo %s.", file_path)
        df = pd.read_parquet(file_path)
        logging.info("Dados lidos do arquivo %s com sucesso.", file_path)
        return df

    def run_load_pipeline(self, input_dir: Path | str, table_names: list[str]) -> None:
        """Orquestra a leitura e o carregamento sequencial das tabelas informadas."""
        logging.info("Iniciando pipeline de carregamento.")
        base_path = Path(input_dir)

        # Percorre as tabelas na ordem recebida (útil quando há dependências entre tabelas)
        for table in table_names:
            logging.info("Iniciando carregamento de dados na tabela %s.", table)
            file_path = base_path / f"{table}.parquet"
            df = self._read_data_from_parquet(file_path)
            self._load_data_to_postgres(df, table_name=table)

        logging.info("Pipeline de carregamento concluído com sucesso.")

    def execute(self, query: str) -> None:
        """Executa uma instrução SQL (como DDL, TRUNCATE ou manutenção) de forma transacional."""
        logging.info("Executando a query.")
        # begin() abre uma transação e faz commit automático se não houver exceção
        with self.engine.begin() as conn:
            conn.execute(text(query))

        logging.info("Query executada com sucesso.")