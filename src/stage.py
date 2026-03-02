import pandas as pd
import numpy as np

def validate_and_clean(df: pd.DataFrame, source_name: str, config: dict) -> pd.DataFrame:
    """
    Validates the DataFrame against the rules defined in schemas.yaml for a specific source.
    Implements a 'Cleaned' layer by filtering out invalid rows.
    """
    # TODO: Better definition of the validation we need. In this example for simplicity i chose that if a row have an error it will be skiped. Altho this is a posible escenary it's usually better to define diferent tipes of errors, we can even do that on the yml file, critical/medium/notimportant or similar, and even with an accepted porcentaje of failure that can be taken as a 'pass' of the task and if the found rows should be just drop, set as nulls, etc.
    # TODO: This for important task should be really tied to an alerting and monitoring sistem, not done in this example, maybe tied to slack channel, jira ticekt or similar
    # TODO: After all testing is complete and before moving to prd env change prints for logging
    source_cfg = config['sources'].get(source_name)
    if not source_cfg:
        raise ValueError(f"Source {source_name} not supported")

    columns_cfg = source_cfg.get('columns', [])
    initial_count = len(df)
    
    print(f"Validation for {source_name} ")

    valid_mask = pd.Series([True] * len(df))

    for col_info in columns_cfg:
        col_name = col_info['name']
        tests = col_info.get('tests', [])

        # Columns in schema
        if col_name not in df.columns:
            print(f"Column '{col_name}' defined in schema but missing in data for {source_name}")
            continue

        for test in tests:
            test_name = test if isinstance(test, str) else list(test.keys())[0]
            
            # NOT NULL Test
            if test_name == "not_null":
                is_null = df[col_name].isna() | df[col_name].astype(str).str.strip() == ""
                if is_null.any():
                    print(f"FAILED not_null: {is_null.sum()} rows found for {source_name}.{col_name}")
                    valid_mask &= ~is_null

            # UNIQUE Test
            elif test_name == "unique":
                is_duplicate = df.duplicated(subset=[col_name], keep='first')
                if is_duplicate.any():
                    print(f"FAILED unique: {is_duplicate.sum()} duplicates found for {source_name}.{col_name}")
                    valid_mask &= ~is_duplicate

            # POSITIVE Test
            elif test_name == "positive":
                numeric_series = pd.to_numeric(df[col_name], errors='coerce')
                is_invalid = (numeric_series <= 0) | numeric_series.isna()
                if is_invalid.any():
                    print(f"FAILED positive: {is_invalid.sum()} rows with value <= 0 for {source_name}.{col_name}")
                    valid_mask &= ~is_invalid

            # ACCEPTED VALUES Test
            elif test_name == "accepted_values":
                allowed = [str(v).upper() for v in test["accepted_values"]]
                col_upper = df[col_name].astype(str).str.upper()
                is_invalid = ~col_upper.isin(allowed)
                if is_invalid.any():
                    print(f"FAILED accepted_values: {is_invalid.sum()} invalid values for {source_name}.{col_name}. Allowed: {allowed}")
                    valid_mask &= ~is_invalid

    # Apply cleaning
    df_cleaned = df[valid_mask].copy()
    final_count = len(df_cleaned)
    dropped = initial_count - final_count

    if dropped > 0:
        print(f"SILVER LAYER: Dropped {dropped} invalid rows for {source_name}. Remaining: {final_count}")
    else:
        print(f"SILVER LAYER: Data for {source_name} is clean. All {initial_count} rows preserved.")

    return df_cleaned

def normalize_columns(df: pd.DataFrame, source_name: str) -> pd.DataFrame:
    """
    Renames columns to a standard naming convention for downstream analysis.
    This creates the unified interface for the Gold layer.
    """
    # TODO: This is open to debate since it may not be the best approach but the simpler one, i usually prefer leaving all this configuration to the yml files to avoid any errors that may be ocurring due to the mapping apply dirctly and that any change of this configuracion the main python files needs to be changed
    # TODO: Do mapping for all columnswe needed
    if source_name == 'apfel':
        mapping = {
            'event_timestamp': 'event_at',
            'event_type': 'status',
            'amount': 'raw_amount',
            'currency': 'currency',
            'country_code': 'country'
        }
    elif source_name == 'fenster':
        mapping = {
            'ts': 'event_at',
            'type': 'status',
            'price': 'raw_amount',
            'ccy': 'currency',
            'ctry': 'country',
            'cid' : 'customer_uuid'
        }
    elif source_name == 'exchange_rates':
        mapping = {
            'date': 'event_at',
            'currency': 'currency',
            'rate_to_eur': 'rate'
        }
    else:
        return df
    df = df.rename(columns=mapping)

    # Currency normalization
    if 'currency' in df.columns:
        df['currency'] = df['currency'].astype(str).str.upper()
        df['currency'] = df['currency'].replace(['EURO', 'EUROS'], 'EUR')

    # TODO: Do something similar for status to be all in upper

    # Timestamps normalization
    if 'event_at' in df.columns:
        df['event_at'] = pd.to_datetime(df['event_at'], utc=True).dt.tz_localize(None)

    if 'status' in df.columns:
        status_clean = df['status'].astype(str).str.lower()
        is_ren = status_clean.str.contains('renew', regex=True)
        is_can = status_clean.str.contains('cancel', regex=True)
        df['status'] = np.where(is_ren, 'RENEWED',np.where(is_can, 'CANCELLATION','ACQUISITION'))


    return df
