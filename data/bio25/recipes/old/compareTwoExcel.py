import pandas as pd
import numpy as np
# Load only the desired sheet (by name or index)
# You can also use sheet_name=0 to load the first sheet by index
df1 = pd.read_excel('auto_programs_v33.xlsx', sheet_name='DurationPrograms')
df2 = pd.read_excel('auto_programs_v35.xlsx', sheet_name='DurationPrograms')

# Only compare the overlapping region
min_rows = min(df1.shape[0], df2.shape[0])
min_cols = min(df1.shape[1], df2.shape[1])

df1_sub = df1.iloc[:min_rows, :min_cols].copy()
df2_sub = df2.iloc[:min_rows, :min_cols]

comparison_values = df1_sub.values != df2_sub.values
rows, cols = np.where(comparison_values)

# Write differences to a file
with open("Excel_diff.txt", "w", encoding="utf-8") as f:
    f.write('(row, col) : old value --> new value\n')
    for row, col in zip(rows, cols):
        old_val = df1_sub.iloc[row, col]
        new_val = df2_sub.iloc[row, col]
        df1_sub.iloc[row, col] = f'{old_val} --> {new_val}'
        f.write(f"({row}, {col}) : {old_val} --> {new_val}\n")

# Save the modified DataFrame showing diffs
df1_sub.to_excel('Excel_diff.xlsx', index=False, header=True)