import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import pytest
import pandas as pd

try:
    from src.transform import (
        normalize_country,
        clean_apfel,
        clean_fenster,
        apply_fx_rates,
        calculate_monthly_mrr_contribution,
        build_cfo_report,
    )
except ModuleNotFoundError as e:
    print(f"Error importing: {e}")


def test_normalize_country():
    assert normalize_country("DE") == "DE"
    assert normalize_country("GBR") == "GB"
    assert normalize_country("UNITED STATES") == "US"
    assert normalize_country("USA") == "US"
    assert normalize_country("INVALID") == "UNKNOWN"
    assert normalize_country("XX") == "UNKNOWN"
    assert normalize_country(None) == "UNKNOWN"


def test_clean_apfel_imputation_and_cancellation():
    raw_data = pd.DataFrame([
        {
            "event_timestamp": "2025-02-10 14:00:00+00:00",
            "event_type": "SUBSCRIPTION_STARTED",
            "subscription_type": "standard",
            "renewal_period": "monthly",
            "country_code": "DE",
            "currency": "Euro",
            "amount": ""
        },
        {
            "event_timestamp": "2025-02-15 10:00:00+00:00",
            "event_type": "subscription_cancelled",
            "subscription_type": "premium",
            "renewal_period": "yearly",
            "country_code": "GB",
            "currency": "EUR",
            "amount": "119.99"
        }
    ])

    cleaned = clean_apfel(raw_data)
    assert cleaned.loc[0, "amount_clean"] == 5.99
    assert cleaned.loc[0, "currency"] == "EUR"
    assert cleaned.loc[0, "canonical_event"] == "acquisition"
    assert cleaned.loc[1, "amount_clean"] == 0.0
    assert cleaned.loc[1, "canonical_event"] == "cancellation"


def test_mrr_calculation_logic():
    monthly_row = pd.Series({
        "canonical_event": "renewal",
        "subscription_type": "standard_monthly",
        "amount_eur": 12.00
    })
    yearly_row = pd.Series({
        "canonical_event": "acquisition",
        "subscription_type": "premium_yearly",
        "amount_eur": 120.00
    })
    cancelled_row = pd.Series({
        "canonical_event": "cancellation",
        "subscription_type": "premium_yearly",
        "amount_eur": 120.00
    })

    assert calculate_monthly_mrr_contribution(monthly_row) == 12.00
    assert calculate_monthly_mrr_contribution(yearly_row) == 10.00
    assert calculate_monthly_mrr_contribution(cancelled_row) == 0.00


def test_apply_fx_rates_with_fallback():
    events = pd.DataFrame([
        {
            "year_month": "2025-02",
            "currency": "USD",
            "amount_clean": 100.0
        },
        {
            "year_month": "2025-02",
            "currency": "EUR",
            "amount_clean": 50.0
        },
        {
            "year_month": "2025-02",
            "currency": "GBP",
            "amount_clean": 30.0  # Sem taxa na tabela -> deve ir para quarentena
        }
    ])
    fx = pd.DataFrame([
        {"date": "2025-02-01", "currency": "USD", "rate_to_eur": 0.90}
    ])

    valid, quarantined = apply_fx_rates(events, fx)

    # Valida registos aprovados
    assert len(valid) == 2
    assert valid.loc[valid["currency"] == "USD", "amount_eur"].iloc[0] == 90.0
    assert valid.loc[valid["currency"] == "EUR", "amount_eur"].iloc[0] == 50.0

    # Valida isolamento em quarentena
    assert len(quarantined) == 1
    assert quarantined.iloc[0]["currency"] == "GBP"