import requests
import pandas as pd
import io

def check_api_health(config: dict) -> bool:
    """ check if api health is ok """
    base_url = config['api_config']['base_url']
    url = f"{base_url}/health"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        raise Exception(f"API Unreachable: {e}")

    health_status = response.status_code = response.json()
    if health_status.get('status') == 'healthy':
        print("ALL OK")
        return True
    else:
        raise Exception(f"API Health Check: FAILED with status {health_status}")


def load_raw_data(source_name: str, config: dict) -> pd.DataFrame:
    """Load the raw data"""
    # TODO: add a few more test on a base level, maybe something related when reading the JSON and CSV, for example validation for data[events] or that the DF is not empty. Usually the way i work with testing expect for really crital sistems is to implement basics ones and as soon as a new error appears we implement a solution for that to never happend again, is imposible to avoid all errors but is important that they not repeat
    # TODO: After all testing is complete and before moving to prd env change prints for logging
    # TODO: After testing with real sources and desire frecuency see if we need a pagination sistem for the request and in case the sources are too big spliting the load by endpoint could be an option

    source_cfg = config['sources'].get(source_name)
    if not source_cfg:
        raise ValueError(f"Source {source_name} not supported")
    source_format = source_cfg['format']

    base_url = config['api_config']['base_url']
    url = f'{base_url}{source_cfg["endpoint"]}'
    try:
        response = requests.get(url)
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        raise Exception(f'Endpoint {source_name} failed with {e}')

    # Read CSV file
    if source_format == 'csv':
        try:
            df = pd.read_csv(io.BytesIO(response.content))
        except Exception as e:
            raise Exception(f'Failed to parse CSV response for {source_name} with {e}')
        return df

    # Read JSON file
    elif  source_format == 'json':
        try:
            data = response.json()
        except ValueError:
            raise ValueError(f"Json not valid for {source_name} ")
        df = pd.DataFrame(data['events'])
        count_metadata = data.get('count')
        # Small double check
        if count_metadata is not None and count_metadata != len(df):
            print("Warning....")
        return df

    else: raise ValueError(f"Format {source_format} form {source_name} not supported")

