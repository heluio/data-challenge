# Ideal Solution: Cloud Architecture & Scalability

Ideal solution if we can leverage a cloud environment (AWS in this case) as well a data warehouse (redshift for the example). 

Using step Functions as orchestration (using this can grow exponentially and become hard to maintain, in complex environments with a lot of flows I’ll chose something like Airflow to orchestrate, for this example for simplicity I chased SF)

I’d also recommend deploying all the resources, even access, with an infrastructure as code tool like terraform using some CI/CD pipeline (could be GitHub actions in this case) which will allow the implementation of test and better environment differentiation. As a side note, I’d not give any write access on these resources from prd environment to anyone more than an Admin and the SA in charge of deployment.

## Steps to follow in the orchestration

1. **Ingest**: Could be a lambda running a python script that hits the API and drops the results in an S3 in an appropriate forma (Json if the nesting is too complex, or parquet for most cases) and using a partitioned structure by data/hour (depending on the frequency) like `s3://bucket_name/raw/api_name/year=YYYY/month=MM/day=DD/`. For cases where the API is really complex, weird pagination, too many endpoints, etc, we can change the approach and think to use something in the lines of airbyte for the ingest.

2. **Load data into Warehouse (LOAD RAW)**: Depending on warehouse this can be make with different approaches but for simplicity lets say redshift, we can run other lambda that execute the ‘COPY raw_table FROM s3://….’ If we want to make sure to have an idempotent pipe from the start we can either chose to set the name of the file only variant with frecuency (like in shown on the excercise) or if we want to keep files for audit (i tend to go this way)  we can run first a `DELETE FROM raw_table WHERE ingestion_date = execution_date` 

3. **Transform data (FROM RAW TO STAGING)**: if we keep on the lambdas, yet another lambda that runs either, SQL code leveraging the computation of the warehouse, pandas code (if the transformations are too complex, not usually recommended), or some spark code if the case really calls for it or extremes cases (not in lambda, but in a spark environment like WAS glue could be).

4. **Data Quality check (in stage)**: we can perform here some DQ checks using similar approaches as step 3. If the complexity is low, we can even merge these two steps.

5. **Final step, reporting (STAGE TO GOLD)**: Build the corresponding reporting and architecture (let’s say for example star schema) models, similar approach than before, ideally for simple cases lambda calling python code that execute SQL in the warehouse in order to use the already optimized warehouse engine. 

This is all theoretical and should be subject to a POC due to all assumptions specially regarding scaling.

---

**ACLARATION**: base on the coding challenge I’d create a big python function that does all in one, alongside it’s documentation and Readme for simplicity of the interview and testing. NOT IDEAL IN ALMOS ANY CASE.
