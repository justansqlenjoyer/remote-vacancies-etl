from datetime import datetime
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
        bash_command="python /opt/airflow/main.py"
    )
