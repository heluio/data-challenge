import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import logging
import pandas as pd
from src.ingestion import fetch_apfel, fetch_fenster, fetch_exchange_rates

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S"
)

df_apfel = fetch_apfel()
df_fenster = fetch_fenster()
df_fx = fetch_exchange_rates()

# checking general information on the tables

print("--- APFEL COLUMNS ---")
print(df_apfel.info())
print(df_apfel.head(2))

print("\n--- FENSTER COLUMNS ---")
print(df_fenster.info())
print(df_fenster.head(2))

print("\n--- EXCHANGE RATES ---")
print(df_fx.head(5))

# checking categories

print("\n=== APFEL CATEGORIES ===")
print("event_type:", df_apfel["event_type"].unique().tolist())
print("subscription_type:", df_apfel["subscription_type"].unique().tolist())
print("renewal_period:", df_apfel["renewal_period"].unique().tolist())
print("currency:", df_apfel["currency"].unique().tolist())

print("\n=== FENSTER CATEGORIES ===")
print("type:", df_fenster["type"].unique().tolist())
print("plan:", df_fenster["plan"].unique().tolist())
print("ccy:", df_fenster["ccy"].unique().tolist())
print("missing ctry count:", df_fenster["ctry"].isna().sum())

# checking exchange coverage

print("\n=== EXCHANGE RATES RANGE ===")
print("currencies in FX:", df_fx["currency"].unique().tolist())
print("date range in FX:", df_fx["date"].min(), "to", df_fx["date"].max())

out_dir = PROJECT_ROOT / "docs" / "exploration_reports"
out_dir.mkdir(parents=True, exist_ok=True)

profiles = []
for name, df in [("apfel", df_apfel), ("fenster", df_fenster), ("exchange_rates", df_fx)]:
    for col in df.columns:
        profiles.append({
            "source": name,
            "column": col,
            "dtype": str(df[col].dtype),
            "non_null_count": int(df[col].notna().sum()),
            "null_count": int(df[col].isna().sum()),
            "distinct_count": int(df[col].nunique(dropna=False)),
            "sample_value": str(df[col].dropna().iloc[0]) if not df[col].dropna().empty else None
        })
        
pd.DataFrame(profiles).to_csv(out_dir / "schema_profiles.csv", index=False)

df_apfel["currency"].value_counts(dropna=False).reset_index().to_csv(out_dir / "apfel_currencies.csv", index=False)

mask = ~df_apfel["amount"].astype(str).str.replace(".", "", regex=False).str.isdigit()
df_apfel[mask].to_csv(out_dir / "apfel_anomalous_amounts.csv", index=False)

df_fenster[df_fenster["ctry"].isna()].to_csv(out_dir / "fenster_null_ctry.csv", index=False)

pd.DataFrame([
    {"source": "apfel", "attribute": "event_type", "values": str(df_apfel["event_type"].unique().tolist())},
    {"source": "apfel", "attribute": "subscription_type", "values": str(df_apfel["subscription_type"].unique().tolist())},
    {"source": "apfel", "attribute": "renewal_period", "values": str(df_apfel["renewal_period"].unique().tolist())},
    {"source": "apfel", "attribute": "currency", "values": str(df_apfel["currency"].unique().tolist())},
    {"source": "fenster", "attribute": "type", "values": str(df_fenster["type"].unique().tolist())},
    {"source": "fenster", "attribute": "plan", "values": str(df_fenster["plan"].unique().tolist())},
    {"source": "fenster", "attribute": "ccy", "values": str(df_fenster["ccy"].unique().tolist())},
    {"source": "exchange_rates", "attribute": "currency", "values": str(df_fx["currency"].unique().tolist())}
]).to_csv(out_dir / "categories_summary.csv", index=False)