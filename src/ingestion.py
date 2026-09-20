import io
import logging
import os
import requests
import pandas as pd

logger = logging.getLogger(__name__)

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:5050")
LOCAL_DATA_DIR = os.getenv("LOCAL_DATA_DIR", "data")


def fetch_apfel() -> pd.DataFrame:
    """
    Ingests Apfel data.
    
    Attempts to fetch data with Docker API endpoint (/apfel/subscriptions).
    Falls back to data/ directory.

    Returns:
        pd.DataFrame: Unprocessed Apfel subscription events.
    """
    url = f"{API_BASE_URL}/apfel/subscriptions"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            payload = response.json()
            records = payload.get("events", [])
            logger.info("Successfully fetched %d Apfel records from API.", len(records))
            return pd.DataFrame(records)
    except requests.RequestException as exc:
        logger.warning("Failed to reach Apfel API (%s). Falling back to local file.", exc)

    # Local fallback
    local_csv = os.path.join(LOCAL_DATA_DIR, "apfel_subscriptions.csv")
    if os.path.exists(local_csv):
        logger.info("Loading Apfel data from fallback path: %s", local_csv)
        return pd.read_csv(local_csv)

    raise FileNotFoundError(f"Could not load Apfel data from API ({url}) or local path ({local_csv}).")


def fetch_fenster() -> pd.DataFrame:
    """
    Ingests Fenster data.
    
    Attempts to fetch data with Docker API endpoint (/fenster/subscriptions).
    Falls back to data/ directory.

    Returns:
        pd.DataFrame: Unprocessed Fenster subscription events.
    """
    url = f"{API_BASE_URL}/fenster/subscriptions"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            df = pd.read_csv(io.StringIO(response.text))
            logger.info("Successfully fetched %d Fenster records from API.", len(df))
            return df
    except requests.RequestException as exc:
        logger.warning("Failed to reach Fenster API (%s). Falling back to local file.", exc)

    # Local fallback
    local_csv = os.path.join(LOCAL_DATA_DIR, "fenster_subscriptions.csv")
    if os.path.exists(local_csv):
        logger.info("Loading Fenster data from fallback path: %s", local_csv)
        return pd.read_csv(local_csv)

    raise FileNotFoundError(f"Could not load Fenster data from API ({url}) or local path ({local_csv}).")


def fetch_exchange_rates() -> pd.DataFrame:
    """
    Ingests exchange rates (USD to EUR).
    
    Attempts to fetch data with Docker API endpoint (/exchange-rates).
    Falls back to data/ directory.

    Returns:
        pd.DataFrame: Currency exchange rate mapping table.
    """
    url = f"{API_BASE_URL}/exchange-rates"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            logger.info("Successfully fetched exchange rates from API.")
            return pd.read_csv(io.StringIO(response.text))
    except requests.RequestException as exc:
        logger.warning("Failed to reach exchange-rates API (%s). Falling back to local file.", exc)

    # Local fallback
    local_csv = os.path.join(LOCAL_DATA_DIR, "exchange_rates.csv")
    if os.path.exists(local_csv):
        logger.info("Loading exchange rates from fallback path: %s", local_csv)
        return pd.read_csv(local_csv)

    raise FileNotFoundError(f"Could not load exchange rates from API ({url}) or local path ({local_csv}).")