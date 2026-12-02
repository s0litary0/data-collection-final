import sys
from datetime import datetime, timedelta
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))


from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator

from src.conf import get_logger


logger = get_logger(__name__)


def scrape_task():
    from src.scraper import scrape
    from src.models import get_engine, create_tables, get_existing_app_ids

    engine = get_engine()
    create_tables(engine)
    existing = get_existing_app_ids(engine)
    logger.info(f"Existing games in DB: {len(existing)}")
    scrape(target=200, max_scrolls=100, existing_app_ids=existing)
    logger.info("SCRAPE DONE")


def clean_task():
    from src.cleaner import clean
    from src.conf import DATA_DIR

    df = clean(raw_path=DATA_DIR / "games.json")
    df.to_pickle(DATA_DIR / "clean.pkl")
    logger.info(f"CLEAN DONE: {len(df)} rows")


def load_task():
    import pandas as pd
    from src.loader import load
    from src.models import get_engine
    from src.conf import DATA_DIR

    df = pd.read_pickle(DATA_DIR / "clean.pkl")
    total = load(engine=get_engine(), clean_df=df)
    logger.info(f"LOAD DONE: {total} total rows in db")


default_args = {
    "owner": "admin",
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}


with DAG(
    dag_id="steam_pipeline",
    default_args=default_args,
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["steam"],
) as dag:
    t_scrape = PythonOperator(task_id="scrape", python_callable=scrape_task)
    t_clean = PythonOperator(task_id="clean", python_callable=clean_task)
    t_load = PythonOperator(task_id="load", python_callable=load_task)

    t_scrape >> t_clean >> t_load


if __name__ == "__main__":
    dag.test()