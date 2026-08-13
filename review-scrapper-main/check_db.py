from src.cloud_io import MongoIO

io = MongoIO()
rows = io.get_reviews('nike shoes')
rows = list(rows) if rows is not None else []
print('Found', len(rows), 'documents for "nike shoes"')
