import pandas as pd
import numpy as np

def generate_cfo_report(data_frames: dict) -> pd.DataFrame:
    """
    Final Gold Layer: Consolidates normalized data and calculates MRR and business metrics.
    """
    # Apfel have a process status column that could be used to filter, fenster dont have it so i assume all records are completed
    apfel = data_frames.get('apfel')
    apfel = apfel[(apfel['processing_status'].astype(str).str.upper() == 'COMPLETED') | (apfel['processing_status'].isna())]

    fenster = data_frames.get('fenster')
    rates = data_frames.get('exchange_rates')

    if apfel is None or fenster is None or rates is None:
        raise ValueError("Missing required DataFrames to generate the report.")

    apfel['platform'] = 'Apfel'
    fenster['platform'] = 'Fenster'

    apfel['subscription_type'] = apfel['renewal_period'].str.lower()
    fenster['subscription_type'] = np.where(fenster['plan'].str.contains('monthly'), 'monthly', 'yearly')

    combined = pd.concat([apfel, fenster], ignore_index=True)

    combined['event_at'] = pd.to_datetime(combined['event_at'])
    combined['month_year'] = combined['event_at'].dt.to_period('M').dt.to_timestamp()

    rates['event_at'] = pd.to_datetime(rates['event_at'])
    rates['month_year'] = rates['event_at'].dt.to_period('M').dt.to_timestamp()

    df = pd.merge(
        combined, 
        rates[['month_year', 'currency', 'rate']], 
        on=['month_year', 'currency'], 
        how='left'
    )

    df.to_csv('debug2.csv', index=False)
    missing_rates = (df['currency'] == 'USD') & (df['rate'].isna())
    df = df[~missing_rates].copy()

    df['rate'] = df['rate'].fillna(1.0)

    df['amount'] = df['raw_amount'] * df['rate']

    is_active = df['status'] != 'CANCELLATION'

    is_yearly = df['subscription_type'].str.contains('year', case=False)

    df['mrr_contribution'] = np.where(~is_active, 0.0, np.where(is_yearly, df['amount'] / 12, df['amount']))

    # I would change granularity here since seems a bit off. Subscritption type for example dont seems to have a real place but it's done as the requeriment
    dimensions = ['month_year', 'country', 'platform', 'subscription_type']
    report = df.groupby(dimensions).agg(
        acquisitions=('status', lambda x: (x == 'ACQUISITION').sum()),
        renewals=('status', lambda x: (x == 'RENEWED').sum()),
        cancelled=('status', lambda x: (x == 'CANCELLATION').sum()),
        mrr_eur=('mrr_contribution','sum')
    ).reset_index()

    return report
