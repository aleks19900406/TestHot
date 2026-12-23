import xlrd

class DishesCols:
    COL_NAME = 1
    COL_CODE = 2
    COL_LEVEL = 3
    COL_UNIT = 4
    COL_QTY = 5
    COL_CONTAINER = 6
    COL_SHELF = 7
    COL_HEATER = 8
    COL_REG_TEMP = 9
    COL_TYPE = 10
    COL_DURATION = 11
    COL_MW_POWER = 12
    COL_STEAM = 13
# Specify the path to your Excel file
recipe_file = '10072025_V03_Recipes_BIO24.xlsx'

# Open the workbook
wb = xlrd.open_workbook(recipe_file)

# Access the sheet named 'List1'
ws = wb.sheet_by_index(0)

# Initialize an empty dictionary for lookup (if needed for further processing)
lookup = {}

# Iterate through each row in the sheet
for row in range(0, ws.nrows):
        if ws.cell_value(row, DishesCols.COL_NAME) == "code":
            lookup[ws.cell_value(row + 1, DishesCols.COL_CODE).replace(' ','')] = ws.cell_value(
                row + 1, DishesCols.COL_NAME
            )[0:5].replace(' ','')
wb.release_resources()
print('lookup',lookup)