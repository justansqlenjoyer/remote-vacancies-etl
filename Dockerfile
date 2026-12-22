FROM apache/airflow:slim-3.4.1-python3.12

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY sql ./sql

CMD ["python", "main.py"]
