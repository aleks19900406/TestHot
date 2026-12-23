from openpyxl import load_workbook
import os
# Seznam novih imen listov (po vrstnem redu)
new_sheet_names = [[
    "MF_60",
    "MFSA_60",
    "PY_60",
    "PYROSA_60",
    "CST_60",
    "CMW_60",
    "CMWPY_60",
    "CST_45",
    "CMW_45",
    "CMWPY_45",
    "T3v1_45",
    "MW",
    "MF_45"
]
,
[
    "MF_60",
    "MFSA_60",
    "PY_60",
    "PYROSA_60",
    "CST_60",
    "CMW_60",
    "CMWPY_60",
    "CST_45",
    "CMW_45",
    "CMWPY_45",
    "T3v1_45",
    "MF_45"
],
["CSTEAM_60","CSTEAM_45","T3IN1_45"]
]
base_path = os.path.dirname(os.path.abspath(__file__))

# Target subfolder name (relative to script)
subfolder_name = "A800"
# Join to get full path to the subfolder
target_folder = os.path.join(base_path, subfolder_name)
if os.path.exists(target_folder):
    files = os.listdir(target_folder)
    print("Files in folder:", target_folder)
    for filename in files:
        if filename.endswith(".xlsx"):
            # Naloži delovni zvezek
            full_path = os.path.join(target_folder, filename)
            wb = load_workbook(full_path)

            # Preveri, da se število ujemata
            for new_sheet in new_sheet_names:
                if len(wb.sheetnames) != len(new_sheet):
                    #print(f"❌ Število listov in novih imen se ne ujema-->{filename}")
                    continue
                else:
                    for ws, new_name in zip(wb.worksheets, new_sheet):
                        #print(f"Preimenujem '{ws.title}' → '{new_name}'")
                        ws.title = new_name

                    wb.save(full_path)
                    print(f"✅ Vsa imena listov uspešno spremenjena-->{filename}")
