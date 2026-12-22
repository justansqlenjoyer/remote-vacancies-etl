from datetime import datetime, timedelta
from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

with DAG(
    "vacancies_etl",
    start_date=datetime(2026, 12, 22),
    schedule="@daily",
    catchup=False
) as dag:
    run_pipeline = BashOperator(
        task_id="run_main",
        bash_command="python /opt/airflow/main.py",
        execution_timeout=timedelta(minutes=5),
        retries=2,
        retry_delay=timedelta(minutes=1)
    )
