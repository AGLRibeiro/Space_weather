import logging
import hashlib
import pandas as pd
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

class Cme_analysis_transformer:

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
                )

                self.data[column] = self.data[column].mask(
                    self.data[column].str.lower().eq("null"),
                    pd.NA
                )

            except (ValueError, TypeError, AttributeError):
                logging.exception(
                    f"Erro ao padronizar a coluna {column}."
                    )
                raise

        logging.info(f"Colunas {columns} padronizadas.")

    def _create_ids(
            self,
            id_columns = list[str]
    ) -> None:
        
        logging.info("Criando colunas de 'id' e 'event_id'.")

        self.data["event_id"] = pd.factorize(
            pd.MultiIndex.from_frame(self.data[id_columns])
        )[0] + 1

        self.data["id"] = range(1, len(self.data) + 1)

        logging.info("Colunas de ids criadas.")

    def save_star_schema(
            self
    ) -> None:

        logging.info("Salvando eventos distintos.")

        analytics_columns = [
            "time21_5", 
            "latitude", 
            "longitude", 
            "half_angle", 
            "speed", 
            "cme_type", 
            "speed_measured_at_height",
            "associated_cme_start_time", 
            "feature_code"
        ]

        self._create_ids(id_columns = analytics_columns)

        mask_not_distinct = self.data[analytics_columns].duplicated()
        mask_distinct = ~mask_not_distinct

        event_columns = [
            "event_id",
            "associated_cme_id",
            "associated_cme_start_time",
        ]

        physical_columns = [
            "event_id",
            "time21_5",
            "latitude",
            "longitude",
            "half_angle",
            "speed",
            "speed_measured_at_height"
        ]

        metadata_columns = [
            "event_id",
            "associated_cme_link",
            "measurement_technique",
            "image_type",
            "note",
            "link",
            "submission_time"
        ]

        morphological_columns = [
            "event_id",
            "cme_type",
            "feature_code"
        ]

        annotations_columns = [
            "id",
            "event_id",
            "catalog_id",
            "data_level",
            "version_id"
        ]

        annotations_data = self.data[annotations_columns]

        distinct_events_data = self.data.loc[mask_distinct, event_columns]
        distinct_physical_data = self.data.loc[mask_distinct, physical_columns]
        distinct_metadata = self.data.loc[mask_distinct, metadata_columns]
        distinct_morphological_data = self.data.loc[mask_distinct, morphological_columns]

        self._save_silver_data(
            data=distinct_events_data,
            file_name="cme_events"
        )

        self._save_silver_data(
            data=distinct_physical_data,
            file_name="cme_physical"
        )

        self._save_silver_data(
            data=distinct_metadata,
            file_name="cme_metadata"
        )

        self._save_silver_data(
            data=annotations_data,
            file_name="cme_annotations"
        )

        self._save_silver_data(
            data=distinct_morphological_data,
            file_name="cme_morphological"
        )

        logging.info("star schema criado.")


    def run_pipeline_CMEAnalysis(self) -> None:

        logging.info("Executando transformações nos dados de CME")
        self._read_data("cmeanalysis")

        columns_names_to_drop = [
            "isMostAccurate", 
            "tilt", 
            "minorHalfWidth"
        ]

        columns_to_rename = {
            "catalog": "catalog_id",
            "halfAngle": "half_angle",
            "type": "cme_type",
            "speedMeasuredAtHeight": "speed_measured_at_height",
            "associatedCMEID": "associated_cme_id",
            "associatedCMEstartTime": "associated_cme_start_time",
            "associatedCMELink": "associated_cme_link",
            "featureCode": "feature_code",
            "dataLevel": "data_level",
            "associatedCMELink": "associated_cme_link",
            "measurementTechnique": "measurement_technique",
            "imageType": "image_type",
            "submissionTime": "submission_time",
            "versionId": "version_id"
        }
        
        columns_to_normalize_datetime = [
            "time21_5",
            "associated_cme_start_time",
            "submission_time"
        ]

        TZ_SP = "America/Sao_Paulo"

        schema_df = {
            "catalog_id": "string",
            "time21_5": pd.DatetimeTZDtype(unit="us", tz=TZ_SP),
            "latitude": "float64",
            "longitude": "float64",
            "half_angle": "float64",
            "speed": "float64",
            "cme_type": "string",
            "speed_measured_at_height": "float64",
            "associated_cme_id": "string",
            "associated_cme_start_time": pd.DatetimeTZDtype(unit="us", tz=TZ_SP),
            "assiciated_cme_link": "string",
            "feature_code": "string",
            "data_level": "int64",
            "associated_cme_link": "string",
            "measurement_technique": "string",
            "image_type": "string",
            "note": "string",
            "link": "string",
            "submission_time": pd.DatetimeTZDtype(unit="us", tz=TZ_SP),
            "version_id": "int64"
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
            "half_angle": (
                (self.data["half_angle"] >= 0)
                & (self.data["half_angle"] <= 180)
            ),
            "speed": self.data["speed"] >= 0,
            "speed_measured_at_height": self.data["speed_measured_at_height"] >= 0
        }
        
        self._validate_data(conditions=valide_data)

        self.save_star_schema()

        logging.info("Pipeline de transformação de dados bronze para gold concluído.")