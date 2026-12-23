from openpyxl import load_workbook,Workbook


# Load the workbook
wb = load_workbook(filename='20240527_G800_Strings_V22.xlsx')
ws = wb['strName']
# Select the active worksheet (or specify another by name)
ws = wb.active
substring1 ='info'
substring2='Info'
lenMax = 35
getLang = []
counter= 2
wbs = Workbook()
wss = wbs.active 
wss[f'A1'] = 'node'
wss[f'B1'] = 'string'
wss[f'C1'] = 'string leng'
wss[f'D1'] = 'language'
# Iterate through rows and columns
for row in ws.iter_rows(values_only=True):
    for index,find_len in enumerate(row):
        getLang.append(find_len)
        if len(find_len) > lenMax:
            index1 = row[0].find(substring1)
            index2 = row[0].find(substring2)
            if index1 == -1:
                if index2 == -1:
                    counter += 1
                    print(100*'#')
                    print(row[0],find_len,'language-->',getLang[index],'text len -->',len(find_len))
                    wss = wbs.active 
                    wss[f'A{counter}'] = row[0]
                    wss[f'B{counter}'] = find_len
                    wss[f'C{counter}'] = len(find_len) 
                    wss[f'D{counter}'] = getLang[index]
wbs.save(f'tranlationTextLeni_{lenMax}.xlsx')
                    

