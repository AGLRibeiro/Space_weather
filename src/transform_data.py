import logging
import pandas as pd
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

class CmeAnalysisTransformer:
    """Transforma dados brutos de CME (Coronal Mass Ejection) em tabelas Silver."""
    def __init__(self, input_dir: Path | str, output_dir: Path | str) -> None:
        # Converte para Path para evitar inconsistências entre strings e caminhos de diretório
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)

    def _read_data(self, file_name: str) -> pd.DataFrame:
        logging.info("Lendo dados.")
        data_path = self.input_dir / f"{file_name}_data.json"
        df = pd.read_json(data_path)
        logging.info("Dados carregados.")
        return df

    def _save_silver_data(self, df: pd.DataFrame, file_name: str) -> None:
        logging.info("Salvando dados silver no arquivo %s", file_name)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        output_name = self.output_dir / f"{file_name}.parquet"
        # Parquet preserva tipos de dados (como timestamps com fuso) e reduz volume em disco
        df.to_parquet(output_name)
        logging.info("Dados silver salvos.")

    @staticmethod
    def _drop_data(df: pd.DataFrame, columns_names: list[str]) -> pd.DataFrame:
        logging.info("Removendo colunas %s.", columns_names)
        df = df.copy()

        if columns_names:
            df = df.drop(columns=columns_names)

        # Reseta o índice após deduplicar para manter índices contínuos nas etapas seguintes
        df = df.drop_duplicates().reset_index(drop=True)

        logging.info(
            "Colunas %s removidas - %s colunas restantes.",
            columns_names,
            len(df.columns)
        )
        return df

    @staticmethod
    def _normalize_datetime_columns(df: pd.DataFrame, columns_names: list[str]) -> pd.DataFrame:
        logging.info("Convertendo colunas para datetime %s.", columns_names)
        df = df.copy()

        # Padroniza primeiro em UTC e depois converte para o fuso operacional do projeto
        for name in columns_names:
            df[name] = pd.to_datetime(
                df[name],
                utc=True
            ).dt.tz_convert('America/Sao_Paulo')

        logging.info("Colunas convertidas para datetime")

        return df

    @staticmethod
    def _enforce_dataframe_schema(df: pd.DataFrame, schema: dict[str, str]) -> pd.DataFrame:
        logging.info("Definindo os tipos dos dados.")
        df = df.copy()

        for column, type in schema.items():
            if column not in df.columns:
                logging.warning("Coluna %s não encontrada no dataframe.", column)
                continue

            try:
                df[column] = df[column].astype(type)
                logging.info("Coluna %s convertida para o tipo %s.", column, type)

            except (ValueError, TypeError) as e:
                logging.error("Falha ao converter a coluna %s para o tipo %s: %s.", column, type, e)
                raise

            logging.info("Schema do Dataframe definido.")

        return df

    @staticmethod
    def _rename_columns(df: pd.DataFrame, columns_names: dict[str, str]) -> pd.DataFrame:
        logging.info(
            "Renomeando as colunas %s para %s.",
            columns_names.keys(),
            columns_names.values()
        )
        df = df.copy()

        df = df.rename(columns=columns_names)
        logging.info("Colunas renomeadas.")
        return df

    @staticmethod
    def _validate_data(df: pd.DataFrame, conditions: dict[str, pd.Series]) -> pd.DataFrame:
        logging.info("Verificando a validade dos valores.")
        df = df.copy()

        for column in conditions.keys():
            if column not in df.columns:
                logging.warning("Coluna %s não encontrada no dataframe.", column)
                continue

            try:
                mask = conditions[column]
                df = df.loc[mask].copy()

            except Exception as e:
                logging.error("A aplicação do filtro para a coluna %s apresentou o erro: %s.", column, e)

        return df

    @staticmethod
    def _normalize_string_columns(df: pd.DataFrame) -> pd.DataFrame:
        logging.info("Formatando colunas de texto.")
        df = df.copy()

        columns = df.select_dtypes(include=["string", "object"]).columns

        for column in columns:
            try:
                # Remove espaços extras, colapsa múltiplos espaços internos e trata vazios como NA
                df[column] = (
                    df[column]
                    .astype("string")
                    .str.strip()
                    .str.replace(r"\s+", " ", regex=True)
                    .replace("", pd.NA)
                )

                # Converte literal "null" (em qualquer caixa) para valor nulo padrão do pandas
                df[column] = df[column].mask(
                    df[column].str.lower().eq("null"),
                    pd.NA
                )

            except (ValueError, TypeError, AttributeError):
                logging.exception("Erro ao padronizar a coluna %s.", column)
                raise

        logging.info("Colunas %s padronizadas.", list(columns))
        return df

    @staticmethod
    def _normalize_float_columns(df: pd.DataFrame) -> pd.DataFrame:
        logging.info("Formatando colunas numéricas float.")
        df = df.copy()

        columns = df.select_dtypes(include=["float", "Float64"]).columns

        for column in columns:
            try:
                # Normaliza os valores numéricos para float64, garantindo uniformidade de tipos e convertendo valores inválidos em NaN.
                df[column] = pd.to_numeric(df[column], errors="coerce").astype("float64")

            except (ValueError, TypeError):
                logging.exception("Erro ao padronizar a coluna float %s.", column)
                raise

        logging.info("Colunas float %s padronizadas.", list(columns))
        return df

    @staticmethod
    def _create_ids(df: pd.DataFrame, id_columns: list[str]) -> pd.DataFrame:
        logging.info("Criando colunas de 'id' e 'event_id'.")
        df = df.copy()

        # event_id agrupa observações com os mesmos atributos analíticos principais
        df["event_id"] = pd.factorize(
            pd.MultiIndex.from_frame(df[id_columns])
        )[0] + 1

        # id identifica cada registro processado na camada Silver
        df["id"] = range(1, len(df) + 1)

        logging.info("Colunas de ids criadas.")

        return df

    
    def save_star_schema(self, df: pd.DataFrame) -> None:
        logging.info("Salvando eventos distintos.")
        df = df.copy()

        # Conjunto de atributos que define um evento analítico distinto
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

        df = self._create_ids(df, analytics_columns)

        mask_not_distinct = df[analytics_columns].duplicated()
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

        annotations_data = df[annotations_columns]

        distinct_events_data = df.loc[mask_distinct, event_columns]
        distinct_physical_data = df.loc[mask_distinct, physical_columns]
        distinct_metadata = df.loc[mask_distinct, metadata_columns]
        distinct_morphological_data = df.loc[mask_distinct, morphological_columns]

        self._save_silver_data(distinct_events_data, file_name="cme_events")
        self._save_silver_data(distinct_physical_data, file_name="cme_physical")
        self._save_silver_data(distinct_metadata, file_name="cme_metadata")
        self._save_silver_data(annotations_data, file_name="cme_annotations")
        self._save_silver_data(distinct_morphological_data, file_name="cme_morphological")

        logging.info("Star Schema criado.")

    def run_pipeline_cme_analysis(self) -> None:

        logging.info("Executando transformações nos dados de CME")
        df = self._read_data("cmeanalysis")

        # Mapeia nomes camelCase da fonte para snake_case padronizado
        columns_to_rename = {
            "catalog": "catalog_id",
            "isMostAccurate": "is_most_accurate",
            "halfAngle": "half_angle",
            "type": "cme_type",
            "speedMeasuredAtHeight": "speed_measured_at_height",
            "associatedCMEID": "associated_cme_id",
            "associatedCMEstartTime": "associated_cme_start_time",
            "associatedCMELink": "associated_cme_link",
            "featureCode": "feature_code",
            "dataLevel": "data_level",
            "measurementTechnique": "measurement_technique",
            "imageType": "image_type", 
            "minorHalfWidth": "minor_half_width",
            "submissionTime": "submission_time",
            "versionId": "version_id"
        }

        columns_names_to_drop = [
            "is_most_accurate", 
            "tilt", 
            "minor_half_width"
        ]
        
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
            "associated_cme_link": "string",
            "feature_code": "string",
            "data_level": "int64",
            "measurement_technique": "string",
            "image_type": "string",
            "note": "string",
            "link": "string",
            "submission_time": pd.DatetimeTZDtype(unit="us", tz=TZ_SP),
            "version_id": "int64"
        }
        # Executa na ordem: renomear -> datas -> textos -> floats -> tipagem -> remoção/dedup -> validação
        df = self._rename_columns(df, columns_to_rename)
        df = self._normalize_datetime_columns(df, columns_to_normalize_datetime)
        df = self._normalize_string_columns(df)
        df = self._normalize_float_columns(df)
        df = self._enforce_dataframe_schema(df, schema_df)
        df = self._drop_data(df, columns_names_to_drop)

        # Regras de domínio físico/geométrico para filtrar registros inválidos antes de persistir
        valid_conditions = {
            "latitude": ((df["latitude"] >= -90) & (df["latitude"] <= 90)),
            "longitude": ((df["longitude"] >= -180) & (df["longitude"] <= 180)),
            "half_angle": ((df["half_angle"] >= 0) & (df["half_angle"] <= 180)),
            "speed": df["speed"] >= 0,
            "speed_measured_at_height": df["speed_measured_at_height"] >= 0
        }
        
        df = self._validate_data(df, valid_conditions)

        self.save_star_schema(df)

        logging.info("Pipeline de transformação de dados Bronze para Silver concluído.")