import os
from datetime import date
from dotenv import load_dotenv
from src.data_extractor import NASA_DONKI_extractor_pipeline
from src.transform_data import Cme_analysis_transformer
from src.warehouse_loader import Warehouse_loader
from config.settings import PATHS_AND_KEYS

API_KEY = PATHS_AND_KEYS["API_KEY"]
USER = PATHS_AND_KEYS["USER"]
PASSWORD = PATHS_AND_KEYS["PASSWORD"]
HOST = PATHS_AND_KEYS["HOST"]
PORT = PATHS_AND_KEYS["PORT"]
DATABASE = PATHS_AND_KEYS["DATABASE"]
BRONZE_DATA_DIR = PATHS_AND_KEYS["BRONZE_DATA_DIR"]
SILVER_DATA_DIR = PATHS_AND_KEYS["SILVER_DATA_DIR"]
GOLD_DATA_DIR = PATHS_AND_KEYS["GOLD_DATA_DIR"]

start_date = date(2016, 1, 1)
end_date = date(2026, 11, 26)

if __name__ == "__main__":

    DataExtractor = NASA_DONKI_extractor_pipeline(API_KEY)

    TransformData = Cme_analysis_transformer(
    transform_data=["CMEAnalysis"], 
    input_dir=BRONZE_DATA_DIR,
    output_dir=SILVER_DATA_DIR
    )

    Loader = Warehouse_loader(
        user=USER,
        password=PASSWORD,
        host=HOST,
        port=PORT,
        database=DATABASE
    )

    # O extrator funciona para qualquer endpoint da api, basta adaptar o link e os endpoints desejados
    DataExtractor.run(
        base_url="https://api.nasa.gov/DONKI",                      # Pode ser "https://ccmc.gsfc.nasa.gov/DONKI-API/get"
        endpoints=["CMEAnalysis"],                                  # Pode ser ["CMEAnalysis", "HSS"]
        start_date=start_date,
        end_date=end_date,
        output_dir=BRONZE_DATA_DIR
    )

    # Transformar funciona somente para o CMEAnalysis
    TransformData.run_pipeline_CMEAnalysis()

    # Carregar funciona para qualquer tabela do banco de dados, basta adaptar o nome da tabela e o schema
    Loader.run_load_pipeline(
        input_dir=SILVER_DATA_DIR,
        tables_name=["CME_Analysis", "CME_Annotations"]
    )

