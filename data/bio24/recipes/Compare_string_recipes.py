import openpyxl
import re
import os
from datetime import datetime
file_search = 'Recipes_BIO24'
now = datetime.now()
time_stamp = now.strftime("%Y-%m-%d_%H_%M")
def find_excel_file(root_dir, keyword):
    for file in os.listdir(root_dir):
        if file.endswith('.xlsx') and keyword in file:
            return os.path.join(root_dir, file)
    return None

def compare_string_recipes():
    def preveri_in_zapisi(sheet_name, podatki_list1):
        for vrednost_b, vrednost_f in podatki_list1:
            najdeno = False
            for row in list2.iter_rows(min_row=1):
                cell_b = row[1].value  
                cell_a = row[0].value  
                if cell_b == vrednost_b:
                    najdeno = True
                    cell_a_ociscen = re.sub(r'[N0-9]*', '', str(cell_a))
                    if cell_a_ociscen.strip() != vrednost_f.strip():
                        rezultati_sheet.append([sheet_name, vrednost_b, vrednost_f, cell_a_ociscen, "Neujemanje"])
                    break
            if not najdeno:
                rezultati_sheet.append([sheet_name, vrednost_b, vrednost_f, "", "Ni najdeno v Dishes"])
    file_path = find_excel_file('./', file_search)
    if file_path:
        print("File found:", file_path)
        wb = openpyxl.load_workbook(file_path)
        list2 = wb["Dishes"]
        izhod = f"Rezultati_neujemanja_{time_stamp}.xlsx"
        wb_rezultati = openpyxl.Workbook()
        rezultati_sheet = wb_rezultati.active
        rezultati_sheet.title = "Rezultati"
        rezultati_sheet.append(["List", "Vrednost", "Pričakovano", "Dejansko", "Status"])
        for sheet_name in wb.sheetnames:
            if sheet_name.startswith("M"):
                list1 = wb[sheet_name]
                podatki_list1 = []
                for row in list1.iter_rows(min_row=2):  
                    vrednost_b = row[3].value  
                    vrednost_f = row[5].value  
                    if vrednost_b and vrednost_f:
                        podatki_list1.append((vrednost_b, vrednost_f))
                preveri_in_zapisi(sheet_name, podatki_list1)
        wb_rezultati.save(izhod)
    else:
        print(f"Search file by name {file_search} but not found")
        izhod = ''


if __name__ == "__main__":
    try:
        compare_string_recipes()
    except Exception as e:
        print("An error occurred:",e)