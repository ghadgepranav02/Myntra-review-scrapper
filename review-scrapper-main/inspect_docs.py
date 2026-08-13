from src.cloud_io import MongoIO
rows = MongoIO().get_reviews('nike shoes')
print('Docs:', len(rows))
import pandas as pd

if isinstance(rows, pd.DataFrame):
    print('DataFrame shape:', rows.shape)
    print(rows.head().to_dict(orient='records'))
else:
    for i, r in enumerate(rows):
        print('--- item', i, 'type=', type(r))
        print(repr(r))
