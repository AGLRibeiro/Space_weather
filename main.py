import os
from datetime import date
from dotenv import load_dotenv
from src.data_extractor import NASA_DONKI_extractor_pipeline
from src.transform_data import Cme_analysis_transformer
from src.warehouse_loader import Warehouse
from config.settings import load_settings

settings = load_settings()

start_date = date(2016, 1, 1)
end_date = date(2026, 11, 26)

if __name__ == "__main__":

    DataExtractor = NASA_DONKI_extractor_pipeline(settings.api_key)

    TransformData = Cme_analysis_transformer(
    input_dir=settings.bronze_dir,
    output_dir=settings.silver_dir
    )

    Wr = Warehouse(
        user=settings.user,
        password=settings.password,
        host=settings.host,
        port=settings.port,
        database=settings.database,
        schema="space_weather"
    )

    #O extrator funciona para qualquer endpoint da api, basta adaptar o link e os endpoints desejados
    DataExtractor.run(
        base_url=settings.base_url,
        endpoints=["CMEAnalysis"],                                  # Pode ser ["CMEAnalysis", "HSS"]
        start_date=start_date,
        end_date=end_date,
        output_dir=settings.bronze_dir
    )

    # Transformar funciona somente para o CMEAnalysis
    TransformData.run_pipeline_CMEAnalysis()

    sql_create_tables_dir = settings.sql_dir / "create_gold_tables.sql"

    with open(sql_create_tables_dir, "r", encoding="utf-8") as f:
        create_tables_query = f.read()

    Wr.execute(query="""DROP SCHEMA IF EXISTS space_weather CASCADE;""")
    
    Wr.execute(query=create_tables_query)

    # Carregar funciona para qualquer tabela do banco de dados, basta adaptar o nome da tabela e o schema
    Wr.run_load_pipeline(
        input_dir=settings.silver_dir,
        tables_names=["cme_events", "cme_physical", "cme_morphological", "cme_metadata", "cme_annotations"]
    )

    Wr.close_engine()

