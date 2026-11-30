import pandas as pd
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

class CmeAnalysisTransformer:

    def __init__(
            self,
            input_dir: Path | str,
            output_dir: Path | str
            ) -> None:

        self.data = pd.DataFrame()
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)

    def _read_data(
            self,
            file_name: str
            ) -> None:

        logging.info("Lendo dados.")

        data_path = self.input_dir / f"{file_name}_data.json"
        self.data = pd.read_json(data_path)
        logging.info("Dados carregados.")

    def _save_silver_data(
            self,
            file_name: str,
            data: pd.DataFrame | None = None
            ) -> None:

        if data is None:
            data = self.data
    
        logging.info("Salvando dados silver no arquivo %s", file_name)

        self.output_dir.mkdir(parents=True, exist_ok=True)

        output_name = self.output_dir / f"{file_name}.parquet"

        data.to_parquet(output_name)

        logging.info("Dados silver salvos.")

    def _drop_data(
            self,
            columns_names: list[str]
            ) -> None:

        logging.info(f"Removendo colunas {columns_names}")

        if columns_names:
            self.data = self.data.drop(columns=columns_names)

        self.data = self.data.drop_duplicates()

        logging.info(f"Colunas {columns_names} removidas - {len(self.data.columns)} colunas restantes.")

    def _normalize_datetime_columns(
            self,
            columns_names: list[str]
    ) -> None:

        logging.info(f"Convertendo colunas para datetime: {columns_names}.")
        for name in columns_names:
            self.data[name] = pd.to_datetime(
                self.data[name],
                utc=True
            ).dt.tz_convert('America/Sao_Paulo')

        logging.info("Colunas convertidas para datetime")

    def _enforce_dataframe_schema(
            self,
            schema: dict[str, str]
    ) -> None:
        logging.info("Definindo os tipos dos dados.")

        for column, type in schema.items():

            if column not in self.data.columns:
                logging.warning(f"Coluna {column} não encontrada no dataframe.")
                continue

            try:
                self.data[column] = self.data[column].astype(type)
                logging.info(f"Coluna {column} convertida para o tipo {type}.")

            except (ValueError, TypeError) as e:
                logging.error(f"Falha ao converter a coluna {column} para o tipo {type}: {e}.")
                raise

            logging.info("Schema do Dataframe definido.")

    def _rename_columns(
            self, 
            columns_names: dict[str, str]
            ) -> None:

        logging.info(f"Renomeando as solunas {columns_names.keys()} para {columns_names.values()}.")
        self.data = self.data.rename(columns=columns_names)
        logging.info("Colunas renomeadas.")

    def _validate_data(
            self,
            conditions: dict[str, list[bool]]
            ) -> None:
        logging.info("Verificando a validade dos valores.")

        for column in conditions.keys():

            if column not in self.data.columns:
                logging.warning(f"Coluna {column} não encontrada no dataframe.")
                continue

            try:
                mask = conditions[column]
                self.data = self.data.loc[mask].copy()

            except Exception as e:
                logging.error(f"A aplicação do filtro para a coluna {column} apresentou o erro: {e}.")

    def _normalize_string_columns(self) -> None:
        logging.info(f"Formatando colunas de textos.")

        columns = self.data.select_dtypes(
            include=["string", "object"]
        ).columns

        for column in columns:
            try:
                self.data[column] = (
                    self.data[column]
                    .astype("string")
                    .str.strip()
                    .str.replace(r"\s+", " ", regex=True)
                    .replace("", pd.NA)
                    .replace("null", pd.NA)
                )

            except (ValueError, TypeError, AttributeError):
                logging.exception(
                    f"Erro ao padronizar a coluna {column}."
                    )
                raise

        logging.info(f"Colunas {columns} padronizadas.")

        
    def run_pipeline_CMEAnalysis(self) -> None:

        logging.info("Executando transformações nos dados de CME")
        self._read_data("CMEAnalysis")

        columns_names_to_drop = [
            "catalog", 
            "isMostAccurate", 
            "dataLevel", 
            "tilt", 
            "minorHalfWidth", 
            "versionId"
            ]

        columns_to_rename = {
                    "type": "CMEType"
                }
        
        columns_to_normalize_datetime = [
            "time21_5", 
            "submissionTime"
            ]

        schema_df = {
                    "latitude": "float64",
                    "longitude": "float64",
                    "halfAngle": "float64",
                    "speed": "float64",
                    "CMEType": "string",
                    "speedMeasuredAtHeight": "float64",
                    "associatedCMEID": "string",
                    "associatedCMEstartTime": "string",
                    "featureCode": "string",
                    "associatedCMELink": "string",
                    "measurementTechnique": "string",
                    "imageType": "string",
                    "note": "string",
                    "link": "string"
                }

        self._drop_data(columns_names=columns_names_to_drop)
        self._rename_columns(columns_names=columns_to_rename)
        self._normalize_datetime_columns(columns_names=columns_to_normalize_datetime)
        self._normalize_string_columns()
        self._enforce_dataframe_schema(schema=schema_df)

        valide_data = {
                    "latitude": (
                        (self.data["latitude"] >= -90)
                        & (self.data["latitude"] <= 90)
                    ),
                    "longitude": (
                        (self.data["longitude"] >= -180)
                        & (self.data["longitude"] <= 180)
                    ),
                    "speed": self.data["speed"] >= 0,
                    "speedMeasuredAtHeight": self.data["speedMeasuredAtHeitght"] >= 0
                }
        
        self._validate_data(conditions=valide_data)

        analytics_columns = [
            "time21_5", 
            "latitude", 
            "longitude",
            "halfAngle", 
            "speed", 
            "type", 
            "speedMeasuredAtHeight",
            "featureCode"
            ]

        notes_columns = [
            "associatedCMEID", 
            "associatedCMEstartTime", 
            "measurementTechnique", 
            "imageType",
            "note", 
            "link", 
            "submissionTime"
            ]
        
        AnaliticsData = self.data[analytics_columns].copy()
        NotesData = self.data[notes_columns].copy()

        self._save_silver_data(
            data=AnaliticsData,
            file_name="CMEAnalysis"
            )

        self._save_silver_data(
            data=NotesData,
            file_name="CMEAnalysisNotes"
        )