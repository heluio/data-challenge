# Helu Data Engineering Challenge

# Data Quality Issues

During the challenge some data quality issues where identified, i.e. different country codes, types of subscription, rates missing.

Country codes: for the purpose of the exercise, i decide to go with a hard coded mapping, bu in a real world scenario, I would suggest using a auxiliar table with oficial data for this kind of normalization

Types of subscription: here it was more a matter of understanding the difference between the data of apfel and fenster (two columns 'premium, yearly' vs one column 'premium_yearly') and performing the normalization between them.

Missing prices: as it is a simple scenario, I was able to define the rules and prices for the subscriptions that were missing because it was a new or starting subscription. This would be also something that, in the real-world, I would suggest to rely on an actual "prices" table, for example, to apply this information with precision.

Rates: here we have a problem that, in my pov, should not be treated for now, as it would go over Business/Financial team decision on what data to use. There are lines with dates missing in the exchange rate table, and also currency missing on the exchange table (GBP). In this case, I opted for a quarentine table, with those lines. In a real-world scenario, maybe a similar way would be chosen, with a request for update and correction in the exchange table, so our application would be able to cover all scenarios.


# Database

For this exercise I chose to use duckdb as it is a analytics database, oriented for columns. Also easy to use with python and pandas, and good to simulate idempotence.

In a real world scenario a warehouse already linked to our analytics plataform, or a lakehouse using parquet files and the use of pyspark, depending on the volume of data, would be reasonable solutions.

I also decided to use full refresh on duckDB to assure the idempotence. In a real-world scenario I would implement an incremental load with a primary key and a timestamp of the last execution so the script would only process the delta. This way we would ingest new data and update changed but already existing data in our db.

# Observation

I exported some information in CSV for double checking in some of the scripts. I opted to leave this exports in the code to keep visible part of my thinking lineage during the exercise.

# Instructions

### Dependencies

```bash
pip install -r requirements.txt
```

### Unit tests

```bash
python -m pytest tests/test_transform.py -v
```

### ETL Pipeline

This runs the ingestion, transformation, load the data into db and also export a CSV for exercise purposes.

```bash
python main.py
```

### Query DB

```bash
python scripts/query_db.py
```