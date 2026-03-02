# Helu Data Challenge — Solution Overview

---

## How to Run

### 1. Prerequisites
- Docker & Docker Compose
- Python 3.10+
- Pandas, PyYAML, NumPy, and SQLite3 (built-in with Python)

### 2. Start the Subscription API
From the project root, run:
```bash
docker compose up --build -d
```
*Note: The `-d` flag runs it in the background so you can keep using your terminal.*

### 3. Run the Data Pipeline
Execute the main script to ingest, clean, and model the data from the src folder:
```bash
python3 main.py
```
This will generate the corresponding DB `reports.db`.

---

## How to Query the Report

The final report is stored in a **SQLite database** (`reports.db`) for robust querying.

### Option A: Using SQLite CLI
```bash
sqlite3 reports.db
sqlite> SELECT country, platform, SUM(mrr_eur) FROM cfo_metrics GROUP BY 1, 2;
```

### Option B: Using Python/Pandas
```python
import sqlite3
import pandas as pd

with sqlite3.connect('reports.db') as conn:
    report = pd.read_sql("SELECT * FROM cfo_metrics", conn)
    print(report.head())
```

#### docs on how to use sqlite3: https://docs.python.org/3/library/sqlite3.html

---

## Design Decisions & Architecture

### 1. Multi-Layer Architecture (Medallion-ish)
- **Bronze (Load)**: Raw data ingestion from JSON/CSV endpoints.
- **Silver (Stage)**: Data quality enforcement. We drop rows with nulls in PKs, negative amounts, or invalid status/currency.
- **Gold (Models)**: Business logic application. This is where currency conversion and MRR calculations happen.

### 2. Normalization Logic
- **Currency**: All amounts are converted to **EUR** using the most recent monthly exchange rate.
- **Status Mapping**: Unified diverse platform statuses into three core categories: `ACQUISITION`, `RENEWAL`, and `CANCELLATION`.
- **Subscription Types**: Standardized into `monthly` and `yearly` to ensure clean groupings.

### 3. MRR Calculation
- **Prorating**: Yearly plans are divided by 12 to reflect actual "Monthly Recurring Revenue".
- **Business Rule**: Cancelled subscriptions contribute **0.0** to the MRR of the period, as per the CFO's requirement.


---

## Next Steps & Improvements
If this were a production system and we chose to keep it productive:
0. **Resolve and redifene the code base on all TODO missing**
1. **Real review of bussness logic**: see if the requeriments are according to the real need, for example if granularity is ok and review if asumptions were correct (i assumed for example that legacy column did not matter at all)
2. **Schema Evolution**: Move mapping and validation rules (like status keywords) to `schemas.yaml` to avoid hardcoding logic in Python. Add missing ones
3. **Extra Test**: Most of the test were implemented as a demo, more test should be implemented base on the quality of the current data, for example we have in the report some empty fields in the country column
4. **Incremental Loading**: Transition from "Full Refresh" to an incremental strategy using watermarks (event timestamps) to save resources.
5. **Observability**: Add a logging and alerting system to notify the team if data quality drops (e.g., more than 5% of rows rejected in the Silver layer).
6. **CI/CD Pipeline**: Automate the execution and testing of the pipeline upon every code change.

---

## Original Task Description

# Data Engineering — Technical Assignment

The goal of this assignment is:
- **For you:** To see what type of issues you will be expected to work on at Helu.
- **For us:** To see how you think and approach tasks.

## Problem Statement

A SaaS company sells its app on two different platforms. The CFO needs a financial report that tracks metrics for both platforms (including acquisitions, renewals, and MRR), for each country per month. Currently, the CFO has to analyse the financial reports on each platform separately, which is too time-consuming!

The Data Engineering team is tasked with ingesting subscription events from each platform and outputting a consolidated report. The Analytics team will then build a visualisation for the CFO on top of it.

> **MRR Definition:** The total monthly revenue expected from active subscriptions at the end of each reporting period. Cancelled subscriptions should not contribute to MRR.

---

## Requirements

- Your pipeline should evaluate and fix any data quality issues you identify.
- The consolidated report must include at least the following attributes: `platform`, `subscription_type`, `country`, `acquisitions`, `renewals`, `cancellations`, `mrr_eur`.
- Subscription events and exchange rates should be ingested from the Docker-based API (see [Data Sources](#data-sources) below).
- The report should be stored in a **queryable format** (please document reasons for your storage decision).
- The pipeline should be **idempotent**.

---

## Data Sources

### Starting the Subscription API

Run the following command from the project root to build and start the data API:

```bash
docker compose up --build
```

Verify it's running:
```bash
curl http://localhost:5050/health
```

Once running, the following endpoints are available at `http://localhost:5050`:

| Endpoint | Format | Description |
|----------|--------|-------------|
| `/apfel/subscriptions` | JSON | Apfel platform subscription events |
| `/fenster/subscriptions` | CSV | Fenster platform subscription events |
| `/exchange-rates` | CSV | Exchange rates |
| `/health` | JSON | Health check |

> **Note:** There is no provided schema documentation for these endpoints. Data exploration is part of the exercise.

> If you have problems running or setting up Docker, you can use the CSV source files in the `data/` directory directly instead.

---

## Deliverables

1. **An executable Python (3.10+) solution** that meets all the above requirements.
2. **A schema for the report** should be defined — consider what would make the report meaningful and useful for the CFO.
3. **A README file** that explains:
   - How to run the solution (and any setup required)
   - How to query the report
   - Design decisions you made along the way

Please fork this repository and submit your solution as a link to your fork. You are free to use any libraries you prefer.

### Stretch Goals

These are optional — only if you have time and want to go further:

- Add validation or quality checks on the final report
- Write meaningful tests

---

## Guidelines

- Think of this assessment as a real project at Helu.
- Ensure your code is of **high quality** and follows best design practices. However, there is no need to implement a production-ready, infinitely scalable solution (running the solution locally is sufficient).
- **Time expectation:** The solution should take around **3 hours**. If it takes longer for any reason, or you don't have enough time for all deliverables, that's no problem! In that case, write down how you would have solved it in the README or add relevant code comments.
- The problem is intentionally vaguely defined (e.g. what storage to use) — we're interested in how you approach problems and make decisions with limited information.
- **We evaluate understanding over output.** You should be able to explain your code and design choices in a follow-up interview.

Good luck and have fun!
