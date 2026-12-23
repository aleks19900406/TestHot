from openpyxl import load_workbook, Workbook
import os
folder_path = os.path.dirname(os.path.abspath(__file__))  # Get script location

excel_files = [f for f in os.listdir(folder_path) if f.endswith(('.xlsx', '.xls'))]

print("Excel files found:")
recipes_file ={}
for index,file in enumerate(excel_files):
    recipes_file[index] =file
print(recipes_file)        
# Get user input and convert to integer
file1_key = int(input("Enter the first Excel key number (e.g., 0 for first file): "))
file2_key = int(input("Enter the second Excel key number (e.g., 1 for second file): "))

# Get filenames from dictionary
file1 = recipes_file.get(file1_key)
file2 = recipes_file.get(file2_key)

# Create full paths
file1_path = os.path.join(folder_path, file1)
file2_path = os.path.join(folder_path, file2)

wb1 = load_workbook(file1_path)
wb2 = load_workbook(file2_path)

# Select the active sheets
ws1 = wb1.active
ws2 = wb2.active

# Create a new workbook and sheet
merged_wb = Workbook()
merged_ws = merged_wb.active

# Copy data from first sheet
for row in ws1.iter_rows(values_only=True):
    merged_ws.append(row)

# Copy data from second sheet (skip the header if needed)
for row in ws2.iter_rows(values_only=True):
    merged_ws.append(row)

# Save the merged workbook
merged_wb.save("20241002_G800_Strings_V32.xlsx")

print("Files merged successfully!")
