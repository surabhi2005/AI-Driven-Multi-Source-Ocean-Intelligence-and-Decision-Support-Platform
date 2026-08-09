import pandas as pd
from collections import Counter
from pathlib import Path

path = Path(__file__).resolve().parents[3] / 'processed' / 'ocean_features.parquet'
print('path', path)
df = pd.read_parquet(path)
print('total columns', len(df.columns))
c = Counter(df.columns)
dups = [col for col, count in c.items() if count > 1]
print('duplicates:', dups)
for col in dups:
    positions = [i for i, x in enumerate(df.columns) if x == col]
    print(col, positions)
print('first 60 columns:', list(df.columns[:60]))
