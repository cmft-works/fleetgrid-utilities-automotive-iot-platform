# FleetGrid — Utilities & Automotive IoT Predictive Maintenance Platform

Vehicle telemetry dashboards, connected-vehicle services, predictive maintenance APIs, sensor anomaly detection, and observability patterns.

## Business Questions
- Asset health scoring for vehicles, transformers, meters, and EV chargers
- Telemetry anomaly detection for temperature, vibration, voltage, and sensor errors
- Field maintenance priority queue for SLA and outage risk

## What Makes It Senior
- Contract-first data quality before mart publishing
- Synthetic domain data with realistic relationships
- Gold marts designed for executive BI
- Snowflake masking/governance example
- dbt-style and Airflow/Databricks artifacts
- FastAPI scoring stub and CI/CD tests

## Run
```bash
pip install -r requirements.txt
python src/pipeline.py
pytest
```
