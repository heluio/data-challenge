import pandas as pd
import yaml
import sqlite3
from load_data import load_raw_data, check_api_health
from stage import validate_and_clean, normalize_columns
from models import generate_cfo_report
# from bucekt_dumpl import dump_raw_in_bucket

def load_config(config_path="../schemas.yaml"):
    """Load the config file"""
    with open(config_path, 'r') as f: return yaml.safe_load(f)


if __name__ == "__main__":
    # Initial config
    config = load_config()
    data_frames = {}
    endpoints = list(config['sources'].keys())
    raw_data_bucket = config['general_config']['bucket_name']
    conn = sqlite3.connect('reports.db')

    # Check API health
    check_api_health(config=config)

    for endpoint in endpoints:
        print(f"loading {endpoint}")
        df = load_raw_data(source_name=endpoint, config=config)

        # dump_raw_in_bucket(df = df, api_name = endpoint, bucket_name = raw_data_bucket)
        df_cleaned = validate_and_clean(df=df,source_name=endpoint, config=config)
        normalize_df = normalize_columns(df=df_cleaned,source_name=endpoint)
        data_frames[endpoint] = normalize_df
        # print(data_frames[endpoint].head())


    report = generate_cfo_report(data_frames=data_frames)

    # To save it: can be really dependant on the situacion, i usually prefer parquet for all the advantage when you are working with data files that are going to be on a datalake or loaded in a warehouse
    # That said when working in a local enviroment usually is best sqlite since is queryable really easy and plug and play almost, but i only see it working on local dev, test or some ad hoc escenario
    # Last option would be CSV, no really love working with it but according to my experience stakeholders tend to prefer it to all else since is really fast to load into excel, tool most of the are really familiar with
    report.to_sql('cfo_metrics', conn, if_exists='replace', index=False)
    conn.close()

