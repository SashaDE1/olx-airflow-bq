import asyncio
import os
import pandas as pd
from playwright.async_api import async_playwright
import pandas_gbq
from google.oauth2 import service_account

# Конфигурация BigQuery
PROJECT_ID = 'olx-data-dwh'
DATASET_TABLE = 'olx_data.pc_components'
CREDENTIALS_PATH = '/opt/airflow/credentials.json'

async def parse_cities_chunk(cities_chunk):

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True) 
        page = await browser.new_page()
        
        scraped_data = [] 
        pages_per_city = 3
        
        for city in cities_chunk:
            for page_num in range(1, pages_per_city + 1):
                url = f"https://www.olx.ua/uk/elektronika/kompyutery-i-komplektuyuschie/komplektuyuschie-i-aksesuary/{city}/?page={page_num}"
                
                try:
                    await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    await asyncio.sleep(3)
                    await page.wait_for_selector('[data-cy="l-card"]', timeout=15000)
                    
                    cards = await page.locator('[data-cy="l-card"]').all()
                    
                    for card in cards:
                        title_element = card.locator('[data-cy="ad-card-title"] h4')
                        title = await title_element.inner_text() if await title_element.count() > 0 else "Без назви"
                        
                        price_element = card.locator('[data-testid="ad-price"]')
                        price = await price_element.inner_text() if await price_element.count() > 0 else "Без ціни"
                        
                        location_element = card.locator('[data-testid="location-date"]')
                        location_date = await location_element.inner_text() if await location_element.count() > 0 else "Без локації"
                        
                        link_element = card.locator('[data-cy="ad-card-title"] a')
                        link = await link_element.get_attribute('href') if await link_element.count() > 0 else ""
                        full_link = f"https://www.olx.ua{link}" if link else "Немає посилання"
                        
                        scraped_data.append({
                            "Назва": title,
                            "Ціна": price,
                            "Локація_та_Дата": location_date,
                            "Посилання": full_link
                        })
                        
                except Exception as e:
                    print(f"Помилка {city} сторінка {page_num}: {e}")
                    continue

        await browser.close()
        
        if not scraped_data:
            print("Немає даних для збереження.")
            return

        df = pd.DataFrame(scraped_data)
        df['Ціна_грн'] = df['Ціна'].str.replace(r'\D', '', regex=True)
        df['Ціна_грн'] = pd.to_numeric(df['Ціна_грн'], errors='coerce') 
        
        try:
            df[['Місто', 'Дата']] = df['Локація_та_Дата'].str.split(' - ', n=1, expand=True)
        except ValueError:
            df['Місто'] = df['Локація_та_Дата']
            df['Дата'] = None
            
        df = df.drop(columns=['Ціна', 'Локація_та_Дата'])
        df = df.dropna(subset=['Назва']) 
        df = df[['Назва', 'Ціна_грн', 'Місто', 'Дата', 'Посилання']] 

        df = df.rename(columns={
            'Назва': 'title',
            'Ціна_грн': 'price_uah',
            'Місто': 'city',
            'Дата': 'date',
            'Посилання': 'url'
        })

        print(f"Зібрано {len(df)} записів. Відправка в BigQuery...")
        try:
            credentials = service_account.Credentials.from_service_account_file(CREDENTIALS_PATH)
            pandas_gbq.to_gbq(
                df, 
                destination_table=DATASET_TABLE, 
                project_id=PROJECT_ID, 
                if_exists='append', 
                credentials=credentials
            )
            print("Дані успішно завантажені в BigQuery.")
        except Exception as e:
            print(f"Помилка завантаження в BQ: {e}")

def run_scraper_sync(cities_chunk):
    asyncio.run(parse_cities_chunk(cities_chunk))