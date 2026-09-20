import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from src.ingestion import fetch_apfel, fetch_fenster

print("Loading data")
df_apfel = fetch_apfel()
df_fenster = fetch_fenster()

print("\n=== APFEL ===")
df_apfel["numeric_amount"] = pd.to_numeric(df_apfel["amount"], errors="coerce")
apfel_pricing = (
    df_apfel.groupby(["subscription_type", "renewal_period"])["numeric_amount"]
    .value_counts(dropna=False)
    .rename("count")
    .reset_index()
)
print(apfel_pricing.to_string(index=False))

print("\n=== FENSTER ===")
fenster_pricing = (
    df_fenster.groupby("plan")["price"]
    .value_counts(dropna=False)
    .rename("count")
    .reset_index()
)
print(fenster_pricing.to_string(index=False))