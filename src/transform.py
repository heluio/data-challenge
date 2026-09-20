import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

APFEL_PRICE_CATALOG = {
    ("standard", "monthly"): 5.99,
    ("standard", "yearly"): 59.99,
    ("premium", "monthly"): 12.99,
    ("premium", "yearly"): 119.99,
}

COUNTRY_MAP = {
    "DE": "DE", "DEU": "DE", "GERMANY": "DE",
    "GB": "GB", "GBR": "GB", "UK": "GB", "UNITED KINGDOM": "GB",
    "US": "US", "USA": "US", "UNITED STATES": "US",
}

def normalize_country(val) -> str:
    if pd.isna(val):
        return "UNKNOWN"
    val_clean = str(val).strip().upper()
    if val_clean in COUNTRY_MAP:
        return COUNTRY_MAP[val_clean]
    if val_clean in ["INVALID", "XX", "", "NONE", "NAN"]:
        return "UNKNOWN"
    return val_clean

def clean_apfel(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["platform"] = "Apfel"
    df["event_date"] = pd.to_datetime(df["event_timestamp"], utc=True).dt.tz_localize(None)
    df["year_month"] = df["event_date"].dt.strftime("%Y-%m")
    df["event_type_raw"] = df["event_type"].astype(str).str.upper().str.strip()
    df["sub_type_raw"] = df["subscription_type"].astype(str).str.lower().str.strip()
    df["renewal_period_raw"] = df["renewal_period"].astype(str).str.lower().str.strip()
    df["subscription_type"] = df["sub_type_raw"] + "_" + df["renewal_period_raw"]
    df["country"] = df["country_code"].apply(normalize_country)
    
    currency_norm = df["currency"].astype(str).str.upper().str.strip()
    df["currency"] = currency_norm.replace({"EURO": "EUR"})
    df["amount_clean"] = pd.to_numeric(df["amount"], errors="coerce")

    event_map = {
        "SUBSCRIPTION_STARTED": "acquisition",
        "SUBSCRIPTION_RENEWED": "renewal",
        "SUBSCRIPTION_CANCELLED": "cancellation"
    }
    df["canonical_event"] = df["event_type_raw"].map(event_map).fillna("unknown")

    for (stype, period), default_price in APFEL_PRICE_CATALOG.items():
        mask_missing = (
            (df["amount_clean"].isna()) &
            (df["sub_type_raw"] == stype) &
            (df["renewal_period_raw"] == period) &
            (df["canonical_event"] != "cancellation")
        )
        df.loc[mask_missing, "amount_clean"] = default_price

    df.loc[df["canonical_event"] == "cancellation", "amount_clean"] = 0.0

    return df[[
        "platform", "event_date", "year_month", "canonical_event",
        "subscription_type", "country", "currency", "amount_clean"
    ]]

def clean_fenster(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["platform"] = "Fenster"
    df["event_date"] = pd.to_datetime(df["ts"], utc=True).dt.tz_localize(None)
    df["year_month"] = df["event_date"].dt.strftime("%Y-%m")
    df["subscription_type"] = df["plan"].astype(str).str.lower().str.strip()
    df["country"] = df["ctry"].apply(normalize_country)
    df["currency"] = df["ccy"].astype(str).str.upper().str.strip()

    type_norm = df["type"].astype(str).str.lower().str.strip()
    event_map = {
        "new": "acquisition",
        "renew": "renewal",
        "cancel": "cancellation"
    }
    df["canonical_event"] = type_norm.map(event_map).fillna("unknown")
    df["amount_clean"] = pd.to_numeric(df["price"], errors="coerce").fillna(0.0)
    df.loc[df["canonical_event"] == "cancellation", "amount_clean"] = 0.0

    return df[[
        "platform", "event_date", "year_month", "canonical_event",
        "subscription_type", "country", "currency", "amount_clean"
    ]]

def apply_fx_rates(events_df: pd.DataFrame, fx_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = events_df.copy()
    fx = fx_df.copy()

    fx["year_month"] = pd.to_datetime(fx["date"], utc=True).dt.strftime("%Y-%m")
    fx["currency"] = fx["currency"].astype(str).str.upper().str.strip()
    fx["rate_to_eur"] = pd.to_numeric(fx["rate_to_eur"], errors="coerce")

    merged = pd.merge(
        df,
        fx[["year_month", "currency", "rate_to_eur"]],
        on=["year_month", "currency"],
        how="left"
    )

    merged.loc[merged["currency"] == "EUR", "rate_to_eur"] = 1.0

    # missing rates
    mask_missing = merged["rate_to_eur"].isna()
    quarantined = merged[mask_missing].copy()
    valid = merged[~mask_missing].copy()

    if not quarantined.empty:
        logger.warning("%d quarentined for missing exchange rates.", len(quarantined))

    valid["amount_eur"] = valid["amount_clean"] * valid["rate_to_eur"]
    return valid, quarantined

def calculate_monthly_mrr_contribution(row: pd.Series) -> float:
    if row["canonical_event"] == "cancellation":
        return 0.0
    sub_type = str(row["subscription_type"]).lower()
    amount_eur = row["amount_eur"]
    if "yearly" in sub_type or "annual" in sub_type:
        return amount_eur / 12.0
    return amount_eur

def build_cfo_report(events_df: pd.DataFrame) -> pd.DataFrame:
    df = events_df.copy()
    df["mrr_contribution"] = df.apply(calculate_monthly_mrr_contribution, axis=1)
    df["is_acquisition"] = (df["canonical_event"] == "acquisition").astype(int)
    df["is_renewal"] = (df["canonical_event"] == "renewal").astype(int)
    df["is_cancellation"] = (df["canonical_event"] == "cancellation").astype(int)

    group_cols = ["year_month", "platform", "subscription_type", "country"]
    report = df.groupby(group_cols, as_index=False).agg(
        acquisitions=("is_acquisition", "sum"),
        renewals=("is_renewal", "sum"),
        cancellations=("is_cancellation", "sum"),
        mrr_eur=("mrr_contribution", "sum")
    )
    report["mrr_eur"] = report["mrr_eur"].round(2)
    return report.sort_values(by=["year_month", "platform", "country", "subscription_type"]).reset_index(drop=True)