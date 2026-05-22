FROM apache/airflow:3.2.1

USER root

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    wget \
    gnupg \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER airflow

RUN pip install --no-cache-dir playwright pandas gspread python-dotenv pandas-gbq google-cloud-bigquery

USER root
RUN playwright install-deps chromium

USER airflow
RUN playwright install chromium
