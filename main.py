import logging
import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.ingestion import fetch_apfel, fetch_fenster, fetch_exchange_rates
from src.transform import clean_apfel, clean_fenster, apply_fx_rates, build_cfo_report
from src.database import persist_warehouse_data, export_cfo_report_csv

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger("main_pipeline")

def run_pipeline():
    logger.info("Starting ETL pipeline...")

    logger.info("Ingesting data...")
    df_apfel_raw = fetch_apfel()
    df_fenster_raw = fetch_fenster()
    df_fx_raw = fetch_exchange_rates()

    logger.info("Cleaning and normalizing...")
    df_apfel_clean = clean_apfel(df_apfel_raw)
    df_fenster_clean = clean_fenster(df_fenster_raw)
    combined_events = pd.concat([df_apfel_clean, df_fenster_clean], ignore_index=True)

    logger.info("Applying rates...")
    valid_events, quarantined_events = apply_fx_rates(combined_events, df_fx_raw)
    
    logger.info("Calculating metrics..")
    cfo_report = build_cfo_report(valid_events)
    persist_warehouse_data(valid_events, quarantined_events, cfo_report)
    export_cfo_report_csv(cfo_report)

    logger.info("ELT pipeline successfully finished")

if __name__ == "__main__":
    run_pipeline()