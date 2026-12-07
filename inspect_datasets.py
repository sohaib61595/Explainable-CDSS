import pandas as pd
import glob
import os

datasets = glob.glob(r"C:\Users\rajan\OneDrive\Desktop\cdss\datasets\*.csv")
print(f"Found {len(datasets)} datasets:")

for d in datasets:
    name = os.path.basename(d)
    print("=" * 60)
    print(f"DATASET: {name}")
    try:
        df = pd.read_csv(d)
        print(f"Shape: {df.shape}")
        print("Columns & Dtypes:")
        print(df.dtypes)
        print("\nFirst 3 rows:")
        print(df.head(3))
        print("\nMissing values:")
        print(df.isnull().sum()[df.isnull().sum() > 0])
        print("\nSummary / Unique targets (if candidate):")
        # print last column value counts as likely target
        target_col = df.columns[-1]
        print(f"Target candidate '{target_col}' value counts:")
        print(df[target_col].value_counts(dropna=False))
    except Exception as e:
        print(f"Error reading {name}: {e}")
