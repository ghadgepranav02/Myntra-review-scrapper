from src.cloud_io import MongoIO
from src.scrapper.scrape import ScrapeReviews
from pymongo import MongoClient
import os

"""
Backfill product link and image for existing collections.
For each collection, run a light search for the product and extract Product Link and Product Image,
then update all documents in the collection to include those fields.
"""

def backfill_all():
    io = MongoIO()
    collections = io.list_collections()
    client = MongoClient(os.getenv('MONGO_DB_URL'))
    db = client[io.mongo_ins.database_name if hasattr(io.mongo_ins, 'database_name') else os.getenv('MONGO_DATABASE_NAME')]

    for coll in collections:
        print('Backfilling', coll)
        # skip empty collections
        if db[coll].count_documents({}) == 0:
            print(' empty, skipping')
            continue
        # try to derive search query from collection name
        search_query = coll.replace('_', ' ')
        try:
            # Use a lighter approach: get product urls from search page then open the first product
            scraper = ScrapeReviews(product_name=search_query, no_of_products=1, headless=True)
            product_urls = scraper.scrape_product_urls(search_query)
            link = None
            img = None
            if product_urls:
                first = product_urls[0]
                try:
                    # extract_reviews will navigate to product page and set product_image
                    prod_rev = scraper.extract_reviews(first)
                    # product_link (full) is built in extract_reviews using the provided path
                    # extract_reviews sets self.product_image when available
                    link = 'https://www.myntra.com' + first if first.startswith('/') else first
                    img = getattr(scraper, 'product_image', None)
                except Exception as e:
                    print(' failed to open product page:', e)

            scraper.driver.quit()

            if link or img:
                update_doc = {}
                if link:
                    update_doc['Product Link'] = link
                if img:
                    update_doc['Product Image'] = img
                result = db[coll].update_many({}, {'$set': update_doc})
                print(' updated', result.modified_count, 'docs')
            else:
                print(' no link/image found by scraper')
        except Exception as e:
            print(' error backfilling', coll, e)

    client.close()

if __name__ == '__main__':
    backfill_all()
