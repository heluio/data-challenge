import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingestion import fetch_apfel, fetch_fenster

df_apfel = fetch_apfel()
df_fenster = fetch_fenster()

print("Frequência de moedas no Apfel:")
print(df_apfel["currency"].value_counts())

print("\nVerificar amount no Apfel com caracteres não numéricos:")
non_numeric = df_apfel[~df_apfel["amount"].astype(str).str.replace(".", "", regex=False).str.isdigit()]
print(non_numeric[["amount", "currency", "event_type"]].head(10))

print("\nLinha com ctry nulo no Fenster:")
print(df_fenster[df_fenster["ctry"].isna()][["id", "ts", "plan", "price", "ccy"]])