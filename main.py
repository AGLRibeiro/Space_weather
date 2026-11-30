import os
from datetime import date
from dotenv import load_dotenv
from src.data_extractor import NASA_DONKI_Extractor_Pipeline
from src.transform_data import CmeAnalysisTransformer
from config.settings import API_KEY, BRONZE_DATA_DIR, SILVER_DATA_DIR

start_date = date(2016, 1, 1)
end_date = date(2026, 11, 26)

if __name__ == "__main__":

    DataExtractor = NASA_DONKI_Extractor_Pipeline(API_KEY)

    TransformData = CmeAnalysisTransformer(
    transform_data=["CMEAnalysis"], 
    input_dir=BRONZE_DATA_DIR,
    outout_dir=SILVER_DATA_DIR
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