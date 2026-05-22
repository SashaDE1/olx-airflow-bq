FROM apache/airflow:3.2.1

# Переключаемся на root для установки системных библиотек Debian
USER root

# Обновляем пакеты и ставим базовые утилиты, необходимые для Playwright
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    wget \
    gnupg \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Переключаемся на пользователя airflow для установки python-библиотек
USER airflow

# Устанавливаем нужные библиотеки для парсера и гугл таблиц
RUN pip install --no-cache-dir playwright pandas gspread python-dotenv pandas-gbq google-cloud-bigquery

# Возвращаемся в root, чтобы установить системные зависимости самого браузера Chromium
USER root
RUN playwright install-deps chromium

# Снова airflow, чтобы скачать сами бинарники браузера в папку пользователя
USER airflow
RUN playwright install chromium