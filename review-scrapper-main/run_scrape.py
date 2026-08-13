from dotenv import load_dotenv
import os
from src.scrapper.scrape import ScrapeReviews
from src.constants import SESSION_PRODUCT_KEY
from src.cloud_io import MongoIO

load_dotenv()

product = "nike shoes"
num = 1

print(f"Starting scrape for '{product}' ({num} products)")
scraper = ScrapeReviews(product_name=product, no_of_products=num, headless=True)
try:
    df = scraper.get_review_data()
    if df is not None:
        print('Scrape returned', len(df), 'rows')
        try:
            io = MongoIO()
            io.store_reviews(product_name=product, reviews=df)
            print('Stored results to MongoDB')
        except Exception as e:
            print('Failed to store to MongoDB:', e)
    else:
        print('No data returned')
except Exception as e:
    print('Error during scrape:', e)
