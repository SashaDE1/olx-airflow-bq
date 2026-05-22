from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, '/opt/airflow/scripts')
from olx_parser import run_scraper_sync

default_args = {
    'owner': 'admin',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

ALL_CITIES = [
    "kyiv", "kharkov", "odessa", "dnepr", "zaporozhe", "lvov", 
    "krivoyrog", "nikolaev", "mariupol", "vinnitsa", "kherson", "poltava", 
    "chernigov", "cherkassy", "zhytomyr", "sumy", "khmelnitskiy", "chernovtsy", 
    "rovno", "kamenets-podolskiy", "kropivnitskiy", "ivano-frankovsk", "kremenchug", "ternopol"
]

chunk_size = len(ALL_CITIES) // 3
chunk_1 = ALL_CITIES[:chunk_size]
chunk_2 = ALL_CITIES[chunk_size:chunk_size*2]
chunk_3 = ALL_CITIES[chunk_size*2:]

with DAG(
    'olx_pc_components_scraper',
    default_args=default_args,
    description='Парсинг комплектующих с OLX в BigQuery',
    schedule='0 5 * * *',
    catchup=False,
    tags=['olx', 'scraping', 'bigquery'],
) as dag:

    task_scrape_chunk_1 = PythonOperator(
        task_id='scrape_chunk_1',
        python_callable=run_scraper_sync,
        op_args=[chunk_1],
    )

    task_scrape_chunk_2 = PythonOperator(
        task_id='scrape_chunk_2',
        python_callable=run_scraper_sync,
        op_args=[chunk_2],
    )

    task_scrape_chunk_3 = PythonOperator(
        task_id='scrape_chunk_3',
        python_callable=run_scraper_sync,
        op_args=[chunk_3],
    )

    task_scrape_chunk_1 >> task_scrape_chunk_2 >> task_scrape_chunk_3