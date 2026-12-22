from curl_cffi import requests
import logging
import pandas as pd
from numpy import nan
from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv("config.env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("etl.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)


def run_sql_file(engine, filename):
    sql_path = Path(__file__).resolve().parent / "sql" / filename
    sql = sql_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(text(sql))
    logging.info(f"Выполнен SQL-файл: {filename}")


def extract_vacancies():
    url = "https://remoteok.com/api"
    try:
        response = requests.get(url, impersonate="chrome", timeout=20)
        response.raise_for_status()
        if not response.text.strip():
            raise ValueError("RemoteOK вернул пустой ответ (возможен rate limit)")
        items = response.json()[1:]
        logging.info(f"Загружено вакансий с RemoteOK: {len(items)}")
        return items
    except Exception as e:
        logging.error(f"Ошибка при получении вакансий с RemoteOK: {e}")
        raise


def extract_rates():
    url = "https://api.nbrb.by/exrates/rates"
    params = {"periodicity": 0}
    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()
        rates = {"BYN": 1.0}
        for item in response.json():
            rates[item["Cur_Abbreviation"]] = item["Cur_OfficialRate"] / item["Cur_Scale"]
        logging.info(f"Загружено {len(rates)} курсов валют. Курс USD: {rates.get('USD')}")
        return rates
    except Exception as e:
        logging.error(f"Ошибка при получении курсов валют НБ РБ: {e}")
        raise


def transform_vacancies(raw_vacancies, rates):
    df = pd.DataFrame(raw_vacancies)
    cols = ["id", "position", "company", "tags", "salary_min", "salary_max", "date"]
    df = df[cols].copy()

    keywords = ("data", "python", "sql", "engineer", "analyst")
    df = df[df["position"].str.lower().str.contains("|".join(keywords), na=False)]

    df["id"] = pd.to_numeric(df["id"])
    df["salary_min"] = pd.to_numeric(df["salary_min"]).replace(0, nan)
    df["salary_max"] = pd.to_numeric(df["salary_max"]).replace(0, nan)

    df["salary_avg_usd"] = ((df["salary_min"] + df["salary_max"]) / 2).round(2)
    df["salary_avg_byn"] = (df["salary_avg_usd"] * rates["USD"]).round(2)

    df["published_at"] = pd.to_datetime(df["date"], utc=True)

    df["tags"] = df["tags"].apply(lambda x: ", ".join(x) if isinstance(x, list) else "")

    final_cols = ["id", "position", "company", "tags", "salary_avg_byn", "published_at"]
    df = df[final_cols].drop_duplicates(subset=["id"])

    logging.info(f"После очистки осталось {len(df)} профильных вакансий.")
    return df


def load_to_db(df):
    min_vacancies = 15
    if len(df) < min_vacancies:
        raise ValueError(f"Подозрительно мало вакансий: {len(df)} (порог {min_vacancies})")

    engine = create_engine(os.getenv("DB_URL"))
    try:
        run_sql_file(engine, "01_init_dwh.sql")

        with engine.begin() as conn:
            conn.execute(text("TRUNCATE TABLE raw.vacancies;"))
            df.to_sql(
                name="vacancies",
                schema="raw",
                con=conn,
                if_exists="append",
                index=False,
            )

        run_sql_file(engine, "02_load_core.sql")
        run_sql_file(engine, "03_marts.sql")
        logging.info(f"Загружено {len(df)} строк в DWH (raw -> core -> mart)")
    finally:
        engine.dispose()

if __name__ == "__main__":
    try:
        raw_vacancies = extract_vacancies()
        rates = extract_rates()
        clean_df = transform_vacancies(raw_vacancies, rates)
        load_to_db(clean_df)
    except Exception as e:
        logging.error(f"Пайплайн упал: {e}", exc_info=True)
        raise