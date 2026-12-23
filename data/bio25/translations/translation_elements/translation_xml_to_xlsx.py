import xml.etree.ElementTree as ET
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill
import os
import pprint
import subprocess
import os
import csv
################################################
def git_pull(repo_path):
    repo_path = os.path.abspath(repo_path)

    subprocess.run(
        ["git", "pull"],
        cwd=repo_path,
        check=True
    )
    
#################################################
wb = Workbook()
default_sheet = wb.active
wb.remove(default_sheet)
sheet = wb.create_sheet(title='Translation')
###########################################
def column_index_to_letter(index):
    letter = ''
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letter = chr(65 + remainder) + letter
    return letter
language_mapping = {
    'en': 'English',
    'cs': 'Czech',
    'da': 'Danish',
    'de': 'German',
    'es': 'Spanish',
    'et': 'Estonian',
    'fi': 'Finnish',
    'fr': 'French',
    'hr': 'Croatian',
    'it': 'Italian',
    'lt': 'Lithuanian',
    'lv': 'Latvian',
    'nl': 'Dutch',
    'no': 'Norwegian',
    'pl': 'Polish',
    'pt': 'Portuguese',
    'ru': 'Russian',
    'sk': 'Slovak',
    'sl': 'Slovenian',
    'sr': 'Serbian',
    'sv': 'Swedish',
    'uk': 'Ukrainian',
    'zh_CN': 'Chinese (Simplified)',
    'zh_TW': 'Chinese (Traditional)',
    'Lokalise':'Lokalise'
}

def normalize_language_code(file: str) -> str:
    """
    Normalizira jezikovno kodo iz imena LanguagePack datoteke.
    Primeri:
      LanguagePack_00.xml      -> en
      LanguagePack_cs.xml      -> cs
      LanguagePack_zh_CN.xml   -> zh_CN
      LanguagePack_zh_TW.xml   -> zh_TW
    """
    parts = file.replace(".xml", "").split("_")

    if len(parts) < 2:
        return None

    code = parts[1]

    if code == "00":
        return "en"

    # Posebna obravnava za kitajščino
    if code == "zh" and len(parts) >= 3:
        return f"zh_{parts[2]}"

    return code

def xml_to_excel_translation_1(name,folder_path):
    # Get all file names in the folder
    file_names = os.listdir(folder_path)
    lang = []
    headers = ['string name']
    headers_1 = ['strLangNative']
    counter = 1

    for file in file_names:
        if file.split("_")[0] == "LanguagePack":
            try:
                language_code = file.split("_")[1].split(".")[0]
                lang_list = file.split("_")[1:3]
                if language_code == "00":
                    language_code = 'en'
                elif language_code == 'zh':
                    language_code="-".join([lang_list[0], lang_list[1].split('.')[0]])
                #print(file,language_code)
                lang.append(language_code)
                headers.insert( counter,language_mapping[language_code])
                headers_1.insert(counter,language_code)
                counter +=1
            except KeyError as key:
                print('language not supported',key)
    sheet.append(headers)
    sheet.append(headers_1)
    text_patterns = {}
    index_lang = 1
    for file in file_names:
        if file.split("_")[0] == "LanguagePack":
            index_lang += 1 
            # Load the XML file
            xml_file = f"{folder_path}/{file}"  # Change this to your actual file path
            tree = ET.parse(xml_file)
            root = tree.getroot()

            # Namespace handling (optional, if needed)
            namespace = {'lps': 'http://candera.eu/LanguagePackSourceSchema'}
            # Define green fill
            column_green = PatternFill(start_color='d2fac3', end_color='d2fac3', fill_type='solid')
            lang_name = PatternFill(start_color='dedeff', end_color='dedeff', fill_type='solid')
            lange_name_short= PatternFill(start_color='deedff', end_color='deedff', fill_type='solid')
            # Iterate through all <lps:Text> elements
            for text_element in root.findall("lps:Localizables/lps:Text", namespace):
                text_id = text_element.get("Id")  # Get the ID attribute
                pattern = text_element.find("lps:FormatPatterns/lps:DefaultFormatPattern/lps:PatternString", namespace)
                
                if pattern is not None:
                    text_patterns[text_id] = pattern.text  # Store in dictionary

            # Print extracted text IDs and their corresponding patterns
            index = 0
            for text_id, pattern_text in text_patterns.items():
                index +=1
                #print(f'{text_id}: {pattern_text}')
                max_length = 50
                if pattern_text is None:
                    pattern_text = ""
                #split_text = [pattern_text[i:i+max_length] for i in range(0, len(pattern_text), max_length)]
                # Join the split text with line breaks
                #formatted_pattern_text = "\n".join(split_text)
                row = [text_id,pattern_text]
                column_letter = column_index_to_letter(index)  # Convert index to column letter
                sheet.column_dimensions[column_letter].width = max_length  # Set column G width
                sheet.cell(row=index+2, column=1, value=row[0])  # Column G
                sheet.cell(row=index+2, column=index_lang, value=row[1])  # Column H
                ### color cell
                sheet.cell(row=index+2, column=1).fill = column_green
                if len(language_mapping) >= index:
                    sheet.cell(row=1, column=index+1).fill = lang_name
                    sheet.cell(row=2, column=index+1).fill = lange_name_short
                    ###
            sheet.freeze_panes = 'B2'  # Freezes rows above and columns to the left of B2

    wb.save(f"Translation_table_{name}1.xlsx")
    print('saved to Translation_table.xlsx')

def xml_to_excel_translation(name, folder_path):
    file_names = os.listdir(folder_path)

    headers = ['string name']
    headers_1 = ['strLangNative']
    counter = 1

    # -------------------------------
    # 1️⃣ HEADERJI (JEZIKI)
    # -------------------------------
    languages = []

    for file in file_names:
        if file.startswith("LanguagePack"):
            try:
                language_code = normalize_language_code(file)
                if not language_code:
                    continue

                languages.append(language_code)
                headers.insert(counter, language_mapping[language_code])
                headers_1.insert(counter, language_code)
                counter += 1

            except KeyError as key:
                print("language not supported:", key)

    sheet.append(headers)
    sheet.append(headers_1)

    # -------------------------------
    # 2️⃣ PRVI PASS – ZBIRANJE PODATKOV
    # -------------------------------
    all_text_ids = set()
    lang_text_ids = {}
    lang_text_patterns = {}

    for file in file_names:
        if not file.startswith("LanguagePack"):
            continue

        language_code = normalize_language_code(file)
        if not language_code:
            continue

        xml_file = f"{folder_path}/{file}"
        tree = ET.parse(xml_file)
        root = tree.getroot()

        lang_text_ids[language_code] = set()
        lang_text_patterns[language_code] = {}

        # ✅ robustno: z ali brez namespace
        texts = root.findall(".//{http://candera.eu/LanguagePackSourceSchema}Text")
        if not texts:
            texts = root.findall(".//Text")

        for text in texts:
            text_id = text.get("Id")
            if not text_id:
                continue

            all_text_ids.add(text_id)
            lang_text_ids[language_code].add(text_id)

            pattern_elem = text.find(
                ".//{http://candera.eu/LanguagePackSourceSchema}PatternString"
            )
            if pattern_elem is not None and pattern_elem.text:
                lang_text_patterns[language_code][text_id] = pattern_elem.text
            else:
                lang_text_patterns[language_code][text_id] = ""

    # -------------------------------
    # 3️⃣ DRUGI PASS – ZAPIS V EXCEL
    # -------------------------------
    column_green = PatternFill(start_color='d2fac3', end_color='d2fac3', fill_type='solid')
    lang_name = PatternFill(start_color='dedeff', end_color='dedeff', fill_type='solid')
    lange_name_short = PatternFill(start_color='deedff', end_color='deedff', fill_type='solid')
    missing_fill = PatternFill(start_color='ffd6d6', end_color='ffd6d6', fill_type='solid')

    index_lang = 1

    for language_code in languages:
        index_lang += 1
        index = 0

        for text_id in sorted(all_text_ids):
            index += 1

            sheet.cell(row=index + 2, column=1, value=text_id).fill = column_green
            cell = sheet.cell(row=index + 2, column=index_lang)

            if text_id in lang_text_ids.get(language_code, set()):
                cell.value = lang_text_patterns[language_code].get(text_id, "")
            else:
                cell.value = ""
                cell.fill = missing_fill

            column_letter = column_index_to_letter(index)
            sheet.column_dimensions[column_letter].width = 50

        sheet.cell(row=1, column=index_lang).fill = lang_name
        sheet.cell(row=2, column=index_lang).fill = lange_name_short

    sheet.freeze_panes = "B2"

    # -------------------------------
    # 4️⃣ KONČNA DETEKCIJA MANJKAJOČIH
    # -------------------------------
    missing_translations = {}

    for lang, ids in lang_text_ids.items():
        missing = all_text_ids - ids
        if missing:
            missing_translations[lang] = missing

    # -------------------------------
    # 5️⃣ ZAPIS MANJKAJOČIH PREVODOV
    # -------------------------------
    if missing_translations:
        missing_sheet = wb.create_sheet(title="Missing translations")
        missing_sheet.append(["Text Id", "Language"])

        row_fill = PatternFill(start_color="ffd6d6", end_color="ffd6d6", fill_type="solid")

        for lang, ids in missing_translations.items():
            for text_id in sorted(ids):
                missing_sheet.append([text_id, lang])
                row_idx = missing_sheet.max_row
                missing_sheet.cell(row=row_idx, column=1).fill = row_fill
                missing_sheet.cell(row=row_idx, column=2).fill = row_fill

        missing_sheet.column_dimensions["A"].width = 60
        missing_sheet.column_dimensions["B"].width = 12

    wb.save(f"Translation_table_{name}.xlsx")
    print(f"saved to Translation_table_{name}.xlsx")

    
def xml_to_dict_translation(name,folder_path):
    file_names = os.listdir(folder_path)
    lang = []
    counter = 1
    language_patterns = {}
    lang_text = {}
    index_lang = 1
    for file in file_names:
        if file.split("_")[0] == "LanguagePack":
            # Load the XML file
            xml_file = f"{folder_path}/{file}"  # Change this to your actual file path
            tree = ET.parse(xml_file)
            root = tree.getroot()
            language_code = file.split("_")[1].split(".")[0]
            lang_list = file.split("_")[1:3]
            if language_code == "00":
                    language_code = 'en'
            elif language_code == 'zh':
                    language_code="-".join([lang_list[0], lang_list[1].split('.')[0]])
            # Namespace handling (optional, if needed)
            namespace = {'lps': 'http://candera.eu/LanguagePackSourceSchema'}
            # Iterate through all <lps:Text> elements
            for text_element in root.findall("lps:Localizables/lps:Text", namespace):
                text_id = text_element.get("Id")  # Get the ID attribute
                pattern = text_element.find("lps:FormatPatterns/lps:DefaultFormatPattern/lps:PatternString", namespace)
                if pattern is not None:
                    if text_id not in language_patterns:
                        language_patterns[text_id] = {}
                    # Store the value in the nested dictionary
                    language_patterns[text_id][language_code] = pattern.text
            index_lang += 1
    return language_patterns


if __name__ == "__main__":
    folder_name = 'elements_gui_sc'
    folder_path = f"{folder_name}/.Translator/" 
    git_pull(folder_name)
    xml_to_excel_translation(folder_name,folder_path)
    #xml_to_excel_translation_1(folder_name,folder_path)
