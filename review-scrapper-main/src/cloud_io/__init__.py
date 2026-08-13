import pandas as pd
from database_connect import mongo_operation as mongo
import os, sys
from dotenv import load_dotenv
from src.constants import *
from src.exception import CustomException

# Load environment variables from .env at module import time.
# Try to locate .env in the project root (two levels above this file).
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
env_path = os.path.join(project_root, ".env")
if os.path.exists(env_path):
    load_dotenv(env_path)
else:
    # Fallback to default behavior (search CWD)
    load_dotenv()


class MongoIO:
    mongo_ins = None

    def __init__(self):
        if MongoIO.mongo_ins is None:
            mongo_db_url = os.getenv(MONGODB_URL_KEY)
            if mongo_db_url is None:
                raise Exception(f"Environment key: {MONGODB_URL_KEY} is not set.")
            MongoIO.mongo_ins = mongo(client_url=mongo_db_url,
                                      database_name=MONGO_DATABASE_NAME)
        self.mongo_ins = MongoIO.mongo_ins

    def store_reviews(self,
                      product_name: str, reviews: pd.DataFrame):
        try:
            collection_name = product_name.replace(" ", "_")
            # Prefer using the existing mongo wrapper instance
            try:
                if self.mongo_ins is not None and hasattr(self.mongo_ins, 'bulk_insert'):
                    return self.mongo_ins.bulk_insert(reviews, collection_name)
            except Exception:
                # fall through to direct pymongo
                pass

            # Fallback: use pymongo directly with retries and batch inserts
            from pymongo import MongoClient, errors
            mongo_db_url = os.getenv(MONGODB_URL_KEY)
            if not mongo_db_url:
                raise Exception(f"Environment key: {MONGODB_URL_KEY} is not set.")

            # Normalize dataframe to list of dicts
            docs = reviews.fillna('').to_dict(orient='records')

            max_retries = 3
            wait_seconds = 2
            last_err = None
            for attempt in range(1, max_retries + 1):
                try:
                    client = MongoClient(mongo_db_url, serverSelectionTimeoutMS=5000)
                    db = client[MONGO_DATABASE_NAME]
                    coll = db[collection_name]
                    # insert in batches of 500
                    batch_size = 500
                    for i in range(0, len(docs), batch_size):
                        coll.insert_many(docs[i:i+batch_size])
                    client.close()
                    return True
                except errors.ServerSelectionTimeoutError as e:
                    last_err = e
                    import time
                    time.sleep(wait_seconds)
                    wait_seconds *= 2
                    continue
                except Exception as e:
                    last_err = e
                    break

            # If we reach here, DB writes failed. Save to local CSV as fallback and raise a helpful error.
            fallback_path = os.path.join(os.getcwd(), f"failed_insert_{collection_name}.csv")
            try:
                reviews.to_csv(fallback_path, index=False)
            except Exception:
                pass
            raise CustomException(last_err or Exception('Failed to store reviews'), sys)

        except Exception as e:
            raise CustomException(e, sys)

    def get_reviews(self,
                    product_name: str):
        try:
            collection_name = product_name.replace(" ", "_")
            # Use pymongo directly to return a clean pandas DataFrame
            from pymongo import MongoClient
            try:
                client = MongoClient(os.getenv(MONGODB_URL_KEY), serverSelectionTimeoutMS=5000)
                db = client[MONGO_DATABASE_NAME]
                coll = db[collection_name]
                docs = list(coll.find({}))
                client.close()

                if not docs:
                    return None

                # Convert ObjectId and nested types to serializable values
                def normalize(doc):
                    nd = {}
                    for k, v in doc.items():
                        if k == '_id':
                            nd[k] = str(v)
                        else:
                            nd[k] = v
                    return nd

                norm_docs = [normalize(d) for d in docs]
                df = pd.DataFrame(norm_docs)
                return df
            except Exception:
                # Fallback to local CSV created by failed inserts
                fallback_path = os.path.join(os.getcwd(), f"failed_insert_{collection_name}.csv")
                if os.path.exists(fallback_path):
                    try:
                        return pd.read_csv(fallback_path)
                    except Exception:
                        return None
                return None

        except Exception as e:
            raise CustomException(e, sys)

    def list_collections(self):
        # Try to use existing database wrapper instance if it exposes a direct method
        try:
            if hasattr(self, 'mongo_ins') and self.mongo_ins is not None:
                # Some wrappers expose a direct method to list collections
                if hasattr(self.mongo_ins, 'list_collections'):
                    return self.mongo_ins.list_collections()
                # try to access a pymongo Database object if available
                if hasattr(self.mongo_ins, 'db') and self.mongo_ins.db is not None:
                    try:
                        return self.mongo_ins.db.list_collection_names()
                    except Exception:
                        pass
        except Exception:
            # ignore and fallback to direct client
            pass

        # Fallback: connect with pymongo directly, with retries and short timeouts
        from pymongo import MongoClient, errors
        mongo_db_url = os.getenv(MONGODB_URL_KEY)
        if mongo_db_url is None:
            raise CustomException(Exception(f"Environment key: {MONGODB_URL_KEY} is not set."), sys)

        max_retries = 3
        wait_seconds = 2
        last_err = None
        for attempt in range(1, max_retries + 1):
            try:
                client = MongoClient(mongo_db_url, serverSelectionTimeoutMS=5000)
                db = client[MONGO_DATABASE_NAME]
                collections = db.list_collection_names()
                client.close()
                return collections
            except errors.ServerSelectionTimeoutError as e:
                last_err = e
                # brief backoff
                import time
                time.sleep(wait_seconds)
                wait_seconds *= 2
                continue
            except Exception as e:
                last_err = e
                break

        # If we get here, try to fall back to local failed_insert_*.csv files so UI remains usable
        local_collections = []
        try:
            for f in os.listdir(os.getcwd()):
                if f.startswith('failed_insert_') and f.endswith('.csv'):
                    name = f.replace('failed_insert_', '').replace('.csv', '')
                    local_collections.append(name)
        except Exception:
            pass

        if local_collections:
            return local_collections

        # If no local fallback, raise a clearer network/DNS error
        raise CustomException(last_err or Exception("Could not list collections"), sys)


