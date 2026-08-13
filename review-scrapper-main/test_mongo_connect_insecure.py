import traceback
from dotenv import load_dotenv
import os

load_dotenv(r'C:\Users\HP\OneDrive\Desktop\Myntra_Review\review-scrapper-main\.env')
uri = os.getenv('MONGO_DB_URL')
print('Using URI:', uri)

from pymongo import MongoClient
try:
    client = MongoClient(uri, serverSelectionTimeoutMS=5000, tls=True, tlsAllowInvalidCertificates=True, tlsAllowInvalidHostnames=True)
    client.admin.command('ping')
    print('Mongo connected (insecure)')
except Exception:
    traceback.print_exc()
