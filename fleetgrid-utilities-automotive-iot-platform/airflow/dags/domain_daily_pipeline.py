from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator
with DAG('fleetgrid-utilities-automotive-iot-platform_daily', start_date=datetime(2026,1,1), schedule='0 6 * * *', catchup=False) as dag:
    run_pipeline = BashOperator(task_id='run_pipeline', bash_command='python src/pipeline.py')
