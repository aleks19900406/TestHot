import pandas as pd

# Read specific columns from the "Hierarhija" sheet
df = pd.read_excel("03022025_V05_M01_MF60.xlsx", sheet_name="Hierarhija", usecols=["B", "C", "D"])

print(df.head())