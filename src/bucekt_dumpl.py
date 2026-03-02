import pandas as pd
import io
import boto3
from datetime import datetime

def dump_raw_in_bucket(df: pd.DataFrame, api_name: str, bucket_name: str):
    """
    Load raw data in bucekt. Format parquet
    Path format: s3://bucket_name/raw/api_name/year=YYYY/month=MM/day=DD/
    """
    # TODO: asumption: 1 day frecuency, review
    # TODO: SA for whatever resource that runs this should have the corresponfing S3 role
    # TODO: Add some more test for the boto3 upload and some logging in case is needed
    date = datetime.now()
    year = date.strftime('%Y')
    month = date.strftime('%m')
    day = date.strftime('%d')

    # I chose parquet for several reasons: is more compress and the fact that is columnar storage make it more eficient but mainly for the errors that sometimes CSV gives you when the data have ,/;/ or other odd character
    filename = f"{api_name}_raw.parquet"
    s3_path = f"s3://{bucket_name}/raw/{api_name}/year={year}/month={month}/day={day}/{filename}"

    buffer = io.BytesIO()
    try:
        df.to_parquet(buffer, index=False, engine='pyarrow')
    except Exception as e:
        raise ValueError(f"Failed to convert to parquet: {e}")
    s3_resource = boto3.resource('s3')
    s3_resource.Object(bucket_name, s3_path.replace(f's3://{bucket_name}/', '')).put(Body=buffer.getvalue())