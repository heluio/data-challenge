import logging
from pathlib import Path
import duckdb
import pandas as pd

logger = logging.getLogger(__name__)
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "helu_warehouse.duckdb"

def get_connection(db_path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(db_path))

def persist_warehouse_data(
    cleaned_events: pd.DataFrame,
    quarantined_events: pd.DataFrame,
    cfo_report: pd.DataFrame,
    db_path: Path = DB_PATH
) -> None:
    logger.info("Persisting data: %s", db_path)
    conn = get_connection(db_path)

    try:
        conn.register("df_cleaned_events", cleaned_events)
        conn.execute("CREATE OR REPLACE TABLE raw_events_cleaned AS SELECT * FROM df_cleaned_events")
        logger.info("Table 'raw_events_cleaned' updated (%d linhas).", len(cleaned_events))

        conn.register("df_quarantined", quarantined_events)
        conn.execute("CREATE OR REPLACE TABLE quarantined_events AS SELECT * FROM df_quarantined")
        logger.info("Table 'quarantined_events' updated (%d linhas).", len(quarantined_events))

        conn.register("df_cfo_report", cfo_report)
        conn.execute("CREATE OR REPLACE TABLE cfo_mrr_report AS SELECT * FROM df_cfo_report")
        logger.info("Table 'cfo_mrr_report' updated (%d linhas).", len(cfo_report))

    finally:
        conn.close()

def export_cfo_report_csv(cfo_report: pd.DataFrame, output_csv_path: Path = None) -> Path:
    if output_csv_path is None:
        output_csv_path = Path(__file__).resolve().parent.parent / "docs" / "cfo_mrr_report.csv"
    output_csv_path.parent.mkdir(parents=True, exist_ok=True)
    cfo_report.to_csv(output_csv_path, index=False)
    logger.info("Report saved: %s", output_csv_path)
    return output_csv_path