from openpyxl import load_workbook

def compare_sheet(file1, file2, sheet_name):
    wb1 = load_workbook(file1, data_only=True)
    wb2 = load_workbook(file2, data_only=True)

    if sheet_name not in wb1.sheetnames:
        print(f"❌ Sheet '{sheet_name}' not found in {file1}")
        return
    if sheet_name not in wb2.sheetnames:
        print(f"❌ Sheet '{sheet_name}' not found in {file2}")
        return

    ws1 = wb1[sheet_name]
    ws2 = wb2[sheet_name]

    max_row = max(ws1.max_row, ws2.max_row)
    max_col = max(ws1.max_column, ws2.max_column)

    differences = []

    for row in range(1, max_row + 1):
        for col in range(1, max_col + 1):
            val1 = ws1.cell(row=row, column=col).value
            val2 = ws2.cell(row=row, column=col).value

            if val1 != val2:
                differences.append((row, col, val1, val2))

    if not differences:
        print(f"✅ Sheet '{sheet_name}' is identical in both files.")
    else:
        print(f"❌ Differences in sheet '{sheet_name}':")
        for row, col, v1, v2 in differences:
            print(f"Cell ({row}, {col}): File1='{v1}' vs File2='{v2}'")

# Example usage
compare_sheet("auto_programs_v31.xlsx", "auto_programs_v33.xlsx",sheet_name="DurationPrograms")