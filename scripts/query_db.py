import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import duckdb
from src.database import DB_PATH

conn = duckdb.connect(str(DB_PATH))

print("=== 1. SUMMARY ===")
q_summary = """
    SELECT 
        SUM(acquisitions) AS total_acquisitions,
        SUM(renewals) AS total_renewals,
        SUM(cancellations) AS total_cancellations,
        ROUND(SUM(mrr_eur), 2) AS total_mrr_eur
    FROM cfo_mrr_report;
"""
print(conn.execute(q_summary).df().to_string(index=False))

print("\n=== 2. MRR per country ===")
q_country = """
    SELECT 
        country,
        SUM(acquisitions) AS acquisitions,
        SUM(renewals) AS renewals,
        SUM(cancellations) AS cancellations,
        ROUND(SUM(mrr_eur), 2) AS total_mrr_eur
    FROM cfo_mrr_report
    GROUP BY country
    ORDER BY total_mrr_eur DESC;
"""
print(conn.execute(q_country).df().to_string(index=False))

print("\n=== 3. MRR TIME EVOLUTION (TOP 5 MONTHS) ===")
q_monthly = """
    SELECT 
        year_month,
        SUM(acquisitions) AS acquisitions,
        SUM(cancellations) AS cancellations,
        ROUND(SUM(mrr_eur), 2) AS monthly_mrr_eur
    FROM cfo_mrr_report
    GROUP BY year_month
    ORDER BY year_month ASC
    LIMIT 5;
"""
print(conn.execute(q_monthly).df().to_string(index=False))

print("\n=== 4. QUARENTINE DATA - EXCHANGE RATE ISSUES ===")
q_quarantine = """
    SELECT 
        platform,
        year_month,
        currency,
        COUNT(*) AS quarentined,
        ROUND(SUM(amount_clean), 2) AS value
    FROM quarantined_events
    GROUP BY platform, year_month, currency
    ORDER BY quarentined DESC;
"""
print(conn.execute(q_quarantine).df().to_string(index=False))

conn.close()