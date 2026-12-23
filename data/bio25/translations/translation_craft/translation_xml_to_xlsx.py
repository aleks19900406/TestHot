import xml.etree.ElementTree as ET
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill
import os
import pprint
import subprocess
import os
#################################################
wb = Workbook()
default_sheet = wb.active
wb.remove(default_sheet)
sheet = wb.create_sheet(title='Translation')
###########################################
def git_pull(repo_path):
    repo_path = os.path.abspath(repo_path)

    subprocess.run(
        ["git", "pull"],
        cwd=repo_path,
        check=True
    )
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
    'zh-CN': 'Chinese (Simplified)',
    'zh-TW': 'Chinese (Traditional)',
    'Lokalise':'Lokalise'
}
def xml_to_excel_translation(name,folder_path):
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

    wb.save(f"Translation_table_{name}.xlsx")
    print('saved to Translation_table.xlsx')
    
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
    folder_name = 'craft_ui_main_gui_sc'
    folder_path = f"{folder_name}/.Translator/" 
    git_pull(folder_name)
    xml_to_excel_translation(folder_name,folder_path)
