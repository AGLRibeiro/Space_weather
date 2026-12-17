from datetime import date
from config.settings import load_settings
from src.data_extractor import NasaDonkiExtractor
from src.transform_data import CmeAnalysisTransformer
from src.warehouse_loader import PostgresClient


def main() -> None:
    """Executa o fluxo ponta a ponta de extração, transformação e carga dos dados de CME."""
    settings = load_settings()

    start_date = date(2016, 1, 1)
    end_date = date(2026, 11, 26)
    
    data_extractor = NasaDonkiExtractor(settings.api_key)
    transform_data = CmeAnalysisTransformer(
        input_dir=settings.bronze_dir,
        output_dir=settings.silver_dir
    )
    warehouse = PostgresClient(
        user=settings.user,
        password=settings.password,
        host=settings.host,
        port=settings.port,
        database=settings.database,
        schema="space_weather"
    )

    try:
        # O extrator suporta múltiplos endpoints da API DONKI (ex.: ["CMEAnalysis", "HSS"])
        data_extractor.run(
            base_url=settings.base_url,
            endpoints=["CMEAnalysis"],                                  # Pode ser ["CMEAnalysis", "HSS"]
            start_date=start_date,
            end_date=end_date,
            output_dir=settings.bronze_dir
        )

        # Transformação específica para o dataset de CMEAnalysis da camada Bronze para Silver
        transform_data.run_pipeline_cme_analysis()
        sql_create_tables_dir = settings.sql_dir / "create_gold_tables.sql"

        with open(sql_create_tables_dir, "r", encoding="utf-8") as f:
            create_tables_query = f.read()

        # Recria o schema (garanta que o SQL recrie/utilize o schema esperado) e aplica o DDL
        warehouse.execute(query="""DROP SCHEMA IF EXISTS space_weather CASCADE;""")
        warehouse.execute(query=create_tables_query)

        # Carrega as tabelas na ordem definida
        warehouse.run_load_pipeline(
            input_dir=settings.silver_dir,
            table_names=[
                "cme_events", 
                "cme_physical", 
                "cme_morphological", 
                "cme_metadata", 
                "cme_annotations"
            ]
        )
    finally:
        warehouse.close_engine()


if __name__ == "__main__":
    main()