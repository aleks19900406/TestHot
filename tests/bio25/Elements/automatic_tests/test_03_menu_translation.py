import os
from random import randint
from time import sleep, time
from types import MethodType
from typing import Callable, cast
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
import re
from tester._doc._bio25 import Bio25
from tester._device._bio25._device import _Bio25Base
from bio25.Elements import dc,test_base_factory
from bio25.data import DATA_ROOT,SELECT_EXECUTOR, TEMP_RANGE, MODEL_SKIPPED_E
from bio25 import DIGITAL_BOX_PATH
from tester.helpers.reader import Engine
from time import sleep,time
from random import randint
from tester.helpers.reader.engine import TesseractReader
from tester.helpers.unittest_addons import (
    TestCase,
    create_test_case,
    get_module,
    get_parametrized_methods_array,
    register_module_class,
)
from .auto_recipes import menu_auto_recipes
menu_tree_path = os.path.join(DATA_ROOT, "function_description")
file_path = file_by_tag_and_extension(
        menu_tree_path, "Elements_menu_tree", "xml")
OVEN_TYPE = dc.Type.Elements
OVEN_BRAND = dc.Brand.DEFAULT
OVEN_MODEL = dc.ModelE.P_MF_SS_MW_PY_ALL_60
doc = Bio25(OVEN_TYPE, OVEN_MODEL, OVEN_BRAND)
doc.configure(DATA_ROOT)
function = [
    "Steam_translation",
    "Combi_steam_translation",
    "Oven_translation",
    "Combi_microwave_translation",
    "Microwave_translation",
    "Non_food_translation",
    "Warming_translation",
    "Preserving_translation",
    "Cool_down_translation",
    "Defrost_translation",
    "Idle_menu_translation",
    "Extra_menu_translation",
    "Plus_menu_translation",
    "Reheat_programs_recipes",
    "Drying_programs_recipes",
    "Defrost_programs_recipes",
]
TEST_LANG_ONE = False  

def check_prerunning_translation(self,comboSystem,program):
    # check proposed parameters
    for index, system_program in enumerate(self.tester.doc.system_programs(program)):
        if self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['CANBEUNLIMITED'] =='YES'  and index== 0:
            time_middle = 59 if comboSystem else 46
            self.tester.device.touch[time_middle].push()  # push time middle
            sleep(2)
        viewDisplay = 'program_combo' if comboSystem else 'program_normal'
        touch_system_down = 51 if comboSystem else 40
        self.text_name(f"Check first screen system translation{system_program}", report_create=10)
        ###################first screen
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(lang_index)
            #if index == 0:
             #   img = self.grab_image(1)
             #   self.compare_text(f'Home button {system_program} {lang}',self.crop_image(img,["program_text", "home"]),self.tester.doc.translation_table[f'BUTTON_HOME'][lang],
             #                       self.tester.doc.translation_table[f'BUTTON_HOME']['en'],language=lang,threshold=0.85)
            img = self.grab_image(-5)
            system = self.normalize_mode(system_program)
            self.compare_text(f'SYSTEM_TITLE down {system_program} {lang}',self.crop_image(img,["program_text", "system_down"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang],
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'],language=lang,threshold=0.9)
            convert_min = system_program in ['Microwave', 'MicrowaveDefrost']
            if convert_min:
                self.compare_text(f'UNIT_MINUTE_SECOND {system_program} {lang}',self.crop_image(img,[f"{viewDisplay}", "h_m"]),self.tester.doc.translation_table[f'UNIT_MINUTE_SECOND'][lang],
                                self.tester.doc.translation_table[f'UNIT_MINUTE_SECOND']['en'],language=lang,threshold=0.9)
            else:
                self.compare_text(f'UNIT_HOUR_MINUTE {system_program} {lang}',self.crop_image(img,[f"{viewDisplay}", "h_m"]),self.tester.doc.translation_table[f'UNIT_HOUR_MINUTE'][lang],
                                self.tester.doc.translation_table[f'UNIT_HOUR_MINUTE']['en'],language=lang,threshold=0.9)
            if lang_index == 5 and TEST_LANG_ONE:
                break
        # go to info
        self.tester.device.touch[49].push(1)  # system text open
        ################### second screen
        self.text_name(f"Check second system info translation {system_program}", report_create=10)
        #SYSTEM_RECOMMENDATION_HOT_AIR
        #SYSTEM_DESCRIPTION_HOT_AIR
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(lang_index)
            #img = self.grab_image(1)
            #self.compare_text(f'Back button {system_program} {lang}',self.crop_image(img,["program_text", "back_stop"]),self.tester.doc.translation_table[f'BUTTON_BACK'][lang],
            #                        self.tester.doc.translation_table[f'BUTTON_BACK']['en'],language=lang,threshold=0.85)
            #self.compare_text(f'Home button {system_program}  {lang}',self.crop_image(img,["program_text", "home"]),self.tester.doc.translation_table[f'BUTTON_HOME'][lang],
            #                        self.tester.doc.translation_table[f'BUTTON_HOME']['en'],language=lang,threshold=0.85)
            img = self.grab_image(-5)
            self.compare_text(f'SYSTEM_TITLE up {system_program}  {lang}',self.crop_image(img,["program_text", "system_up"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang],
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'],language=lang,threshold=0.9)
            string = (
                            self.tester.doc.translation_table[f'SYSTEM_RECOMMENDATION_{system}'][lang] + "\n\n" +
                            self.tester.doc.translation_table[f'SYSTEM_DESCRIPTION_{system}'][lang]
                        )
            string_en = (
                self.tester.doc.translation_table[f'SYSTEM_RECOMMENDATION_{system}']['en'] + "\n\n" +
                self.tester.doc.translation_table[f'SYSTEM_DESCRIPTION_{system}']['en']
            )
            self.tester.device.touch[1].slide(repeat=2, scroll_rotate=True, scroll_direction=True, slide_speed='normal')
            self.tester.device.touch[1].slide(repeat=2, scroll_rotate=False, scroll_direction=True, slide_speed='slow')
            img = self.grab_image(-4)
            self.compare_text(f'Info screen {system_program} {lang}',self.crop_image(img,["program_text", "info_text"]),string,
                                string_en,language=lang,threshold=0.9)
            
            if lang_index == 5 and TEST_LANG_ONE:
                break
        self.tester.device.touch[50].push(1)  # system text close
        self.tester.device.touch[touch_system_down].push(1)  # system down
        sleep(1)
    self.tester.device.touch[29].push(1)  # home

def check_prerunning_translation_extra(self,programCombo,program,buttonStart= 86):
    for index, system_program in enumerate(self.tester.doc.system_programs(program)):
        comboSystem = system_program in programCombo
        viewDisplay = 'program_combo' if comboSystem else 'program_normal'
        self.tester.device.touch[buttonStart+index].push()  # go to program
        sleep(3)
        ## check if push to the time icon
        if self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['CANBEUNLIMITED'] =='YES':
            time_middle = 59 if comboSystem else 46
            self.tester.device.touch[time_middle].push()  # push time middle
            sleep(2)
        self.text_name(f"Check first screen system translation{system_program}", report_create=10)
        ###################first screen
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(lang_index)
            #if index == 0:
                #img = self.grab_image(1)
                #self.compare_text(f'Back button {system_program} {lang}',self.crop_image(img,["program_text", "back_stop"]),self.tester.doc.translation_table[f'BUTTON_BACK'][lang],
                #                        self.tester.doc.translation_table[f'BUTTON_BACK']['en'],language=lang,threshold=0.85)
                #self.compare_text(f'Home button {system_program} {lang}',self.crop_image(img,["program_text", "home"]),self.tester.doc.translation_table[f'BUTTON_HOME'][lang],
                #                        self.tester.doc.translation_table[f'BUTTON_HOME']['en'],language=lang,threshold=0.85)
            img = self.grab_image(-5) 
            system = self.normalize_mode(system_program)
            self.compare_text(f'SYSTEM_TITLE {system_program} {lang}',self.crop_image(img,["program_text", "system_down"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang],
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'],language=lang,threshold=0.9)
            convert_min = system_program in ['Microwave', 'MicrowaveDefrost']
            if convert_min:
                #if system_program == 'MicrowaveDefrost':
                 #   viewDisplay2 ='h_m_min'
                #else:
                viewDisplay2 ='h_m'
                self.compare_text(f'UNIT_MINUTE_SECOND {system_program} {lang} {viewDisplay}',self.crop_image(img,[f"{viewDisplay}", f"{viewDisplay2}"]),self.tester.doc.translation_table[f'UNIT_MINUTE_SECOND'][lang],
                                self.tester.doc.translation_table[f'UNIT_MINUTE_SECOND']['en'],language=lang,threshold=0.9)
            else:
                self.compare_text(f'UNIT_HOUR_MINUTE {system_program} {lang} {viewDisplay}',self.crop_image(img,[f"{viewDisplay}", "h_m"]),self.tester.doc.translation_table[f'UNIT_HOUR_MINUTE'][lang],
                                self.tester.doc.translation_table[f'UNIT_HOUR_MINUTE']['en'],language=lang,threshold=0.9)
            if lang_index == 5 and TEST_LANG_ONE:
                break
        # go to info
        self.tester.device.touch[49].push(1)  # system text open
        ################### second screen
        self.text_name(f"Check second system info translation {system_program}", report_create=10)
        #SYSTEM_RECOMMENDATION_HOT_AIR
        #SYSTEM_DESCRIPTION_HOT_AIR
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(lang_index)
            img = self.grab_image(-5)
            self.compare_text(f'SYSTEM_TITLE {system_program} {lang}',self.crop_image(img,["program_text", "system_up"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang],
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'],language=lang,threshold=0.9)
            string = (
                            self.tester.doc.translation_table[f'SYSTEM_RECOMMENDATION_{system}'][lang] + "\n\n" +
                            self.tester.doc.translation_table[f'SYSTEM_DESCRIPTION_{system}'][lang]
                        )
            string_en = (
                self.tester.doc.translation_table[f'SYSTEM_RECOMMENDATION_{system}']['en'] + "\n\n" +
                self.tester.doc.translation_table[f'SYSTEM_DESCRIPTION_{system}']['en']
            )
            self.tester.device.touch[1].slide(repeat=2, scroll_rotate=True, scroll_direction=True, slide_speed='normal')
            self.tester.device.touch[1].slide(repeat=2, scroll_rotate=False, scroll_direction=True, slide_speed='slow')
            img = self.grab_image(-4)
            self.compare_text(f'Info screen {system_program} {lang}',self.crop_image(img,["program_text", "info_text"]),string,
                                string_en,language=lang,threshold=0.9)
            if lang_index == 5 and TEST_LANG_ONE:
                break
        self.tester.device.touch[50].push(1)  # system text close
        sleep(1)
        self.tester.device.touch[30].push()  # program back
        sleep(3)

def check_idle_extra_menu_translation(self,menu_string_all,view_menu='idle_text'):
    for lang_index,lang in enumerate(self.tester.doc.languages):
        self.tester.device.setLanguages(lang_index)
        img = self.grab_image(-5)
        # check idle menu translation
        if view_menu[:4] =='idle':
            img = self.grab_image(-3)
            if len(menu_string_all) == 1:
                self.compare_text(f'Idle menu {menu_string_all[0]} {lang}',self.crop_image(img,["idle_text", f"idle_2"]),self.tester.doc.translation_table[f'{menu_string_all[0]}'][lang],
                                        self.tester.doc.translation_table[f'{menu_string_all[0]}']['en'],language=lang)
            else:
                for index, menu_string in enumerate(menu_string_all):
                    self.compare_text(f'Idle menu {menu_string} {lang}',self.crop_image(img,[f"{view_menu}", f"idle_{index}"]),self.tester.doc.translation_table[f'{menu_string}'][lang],
                                        self.tester.doc.translation_table[f'{menu_string}']['en'],language=lang)
        # check extra menu translation
        elif view_menu[:5] =='extra':
            if len(menu_string_all) > 9:
                view_menu = 'extra_text_big'
            for index, menu_string in enumerate(menu_string_all):
                #print('all menu','#',menu_string_all,'#',view_menu,'#',len(menu_string_all),'#',index) 
                
                if len(menu_string_all) > 9 and index in (9,10,11): # if extra_text is big > 9
                    img = self.grab_image(-4)
                elif len(menu_string_all) <= 9 and index in (6,7,8): # if extra_text is normal <= 9
                    img = self.grab_image(-4)
                else:
                    img = self.grab_image(-7)
                title_key = f"{menu_string}_TITLE"
                desc_key = f"{menu_string}_DESC"

                extra_string = (
                    self.tester.doc.translation_table[title_key][lang] + " " +
                    self.tester.doc.translation_table[desc_key][lang]
                )

                extra_string_en = (
                    self.tester.doc.translation_table[title_key]['en'] + " " +
                    self.tester.doc.translation_table[desc_key]['en']
                )
                self.compare_text(f'Extras menu {menu_string} {lang} {view_menu}_{index}',self.crop_image(img,[f"{view_menu}", f"extra_{index}"]),extra_string,
                                    extra_string_en,language=lang,threshold=0.9)
                if index == 0:
                    img = self.grab_image(1)
                    self.compare_text(f'Extra in home settings {lang}',self.crop_image(img,["program_text", "extra_home"]),self.tester.doc.translation_table[f'SETTINGS_CONTROL_EXTRAS-IN-HOME_TITLE'][lang],
                                    self.tester.doc.translation_table[f'SETTINGS_CONTROL_EXTRAS-IN-HOME_TITLE']['en'],language=lang,threshold=0.85)
                    #self.compare_text(f'Home button {lang}',self.crop_image(img,["program_text", "home"]),self.tester.doc.translation_table[f'BUTTON_HOME'][lang],
                    #                        self.tester.doc.translation_table[f'BUTTON_HOME']['en'],language=lang,threshold=0.85)
                if index == 5:
                    self.tester.device.touch[2].slide(
                    repeat=3, scroll_rotate=False, scroll_direction=False, slide_speed='fast'
                    )
            self.tester.device.touch[2].slide(
                    repeat=3, scroll_rotate=True, scroll_direction=False, slide_speed='fast'
                    )    
                                
        else:
            self.compare_text(f'Check view xml first name must be idle or extra {menu_string_all} {lang}',self.crop_image(img,[f"display", f"all"]),"Error fine view menu",language=lang)
        
        if lang_index == 5 and TEST_LANG_ONE:
            break

def check_plus_menu_translation(self,menu_string_all,view_menu='plus_menu_text'):
    self.tester.device.touch[46].push()  # time middle
    for lang_index,lang in enumerate(self.tester.doc.languages):
        self.text_name(f"Check translation plus menu main text Lang = {lang}", report_create=10)
        self.tester.device.setLanguages(lang_index)
        self.tester.device.touch[3].slide(
        repeat=3, scroll_rotate=True, scroll_direction=True, slide_speed='fast'
        ) # menu to the begin position
        # plus menu begin
        self.tester.device.touch[3].slide(
        repeat=5, scroll_rotate=False, scroll_direction=True, slide_speed='slow'
        )
        sleep(1)
        img = self.grab_image(1)
        # check idle menu translation
        #pattern = [10, 9, 10]
        pattern = [8, 8, 9]
        for index, menu_string in enumerate(menu_string_all):
            if menu_string == 'PLUS_MENU_TRAYS_TITLE':
                MENU_TRAYS = ['PLUS_MENU_TRAYS_1','PLUS_MENU_TRAYS_2','PLUS_MENU_TRAYS_MULTIPLE']
                for index_tray, string in enumerate(MENU_TRAYS):
                    self.tester.device.touch[97].push()  # menu TRAYS / FOOT PROBE / ADD STEAM 
                    self.tester.device.touch[98+index_tray].push() #LEVEL TRAYS
                    self.tester.device.touch[97].push()
                    img = self.grab_image(0) 
                    string_en = self.tester.doc.translation_table[f'{string}']['en']
                    self.compare_text(f'MENU LEVELS TRAYS string_name = {string} Lang ={lang}',self.crop_image(img,[f"{view_menu}", f"plus_3"]),self.tester.doc.translation_table[f'{string}'][lang],
                                    f'default_en = {string_en}',language=lang,threshold=0.9)
            elif menu_string == 'PLUS_MENU_PREHEAT_FAST_PREHEAT_TITLE':
                MENU_PREHEAT = ['PLUS_MENU_PREHEAT_TITLE','PLUS_MENU_PREHEAT_FAST_PREHEAT_TITLE']
                self.tester.device.touch[96].push()  # PREHEAT
                sleep(0.5)
                self.tester.device.touch[103].push() # fast preheat on
                sleep(0.5)
                self.tester.device.touch[96].push()# PREHEAT
                for index_preheat, string in enumerate(MENU_PREHEAT):
                    self.tester.device.touch[96].push()  # PREHEAT
                    sleep(0.5) 
                    self.tester.device.touch[102+index_preheat].push() # preheat / fast preheat on/off
                    sleep(0.5)
                    self.tester.device.touch[96].push()# PREHEAT
                    img = self.grab_image(0)
                    string_en = self.tester.doc.translation_table[f'{string}']['en']
                    self.compare_text(f'Plus menu string_name  = {string} Lang ={lang}',self.crop_image(img,[f"{view_menu}", f"plus_{index}"]),self.tester.doc.translation_table[f'{string}'][lang],
                                    f'default_en = {string_en}',language=lang,threshold=0.9)
            else:
                if index > 3:
                    move = pattern[index % len(pattern)]
                    self.tester.device.touch[3].slide(
                    repeat=move, scroll_rotate=False, scroll_direction=True, slide_speed='slow'
                    )
                    #if menu_string_all[-1] == menu_string:
                    #   index = 4
                    #else:
                    index = 3
                    img = self.grab_image(1)  #
                string_en = self.tester.doc.translation_table[f'{menu_string}']['en']
                self.compare_text(f'Plus menu string_name  = {menu_string} Lang ={lang}',self.crop_image(img,[f"{view_menu}", f"plus_{index}"]),self.tester.doc.translation_table[f'{menu_string}'][lang],
                                f'default_en = {string_en}',language=lang,threshold=0.9)
        ################################################ description of all plus menu programs ############################################
        self.text_name(f"Check translation plus menu description Lang = {lang}", report_create=10)
        self.tester.device.touch[3].slide(
                repeat=3, scroll_rotate=True, scroll_direction=True, slide_speed='fast'
                ) # menu to the begin position
                # plus menu begin
        sleep(5)
        for index, menu_string in enumerate(menu_string_all):
            if index > 3:
                    move = pattern[index % len(pattern)]
                    self.tester.device.touch[3].slide(
                    repeat=move, scroll_rotate=False, scroll_direction=True, slide_speed='slow'
                    )
            if menu_string =='PLUS_MENU_START_END_TITLE':
                view_menu_plus = 'plus_menu_start_stop'
                all_string_menu = [
                    'PLUS_MENU_START_END_TITLE',
                    'PLUS_MENU_START-END_DESC',# PLUS_MENU_START_END_ADDITIONAL_DESC deleted
                    'PLUS_MENU_START-END_START-TIME',
                    'PLUS_MENU_START-END_END-TIME',
                    'BUTTON_CANCEL',
                    'BUTTON_OK'
                    ]
                view_start_stop = [
                        "text",
                        "description",
                        "start_time",
                        "end_time",
                        "cancel",
                        "ok"
                    ]
                self.tester.device.touch[94].push() # start | stop
                self.tester.device.touch[101].push(3) # end time
                for index, string_menu in enumerate(all_string_menu):
                    if isinstance(string_menu, list):
                        key1, key2 = string_menu
                        string = (
                            self.tester.doc.translation_table[key1][lang] + " " +
                            self.tester.doc.translation_table[key2][lang]
                        )
                        string_en = (
                            self.tester.doc.translation_table[key1]['en'] + " " +
                            self.tester.doc.translation_table[key2]['en']
                        )
                    else:
                        string= self.tester.doc.translation_table[f'{string_menu}'][lang]
                        string_en =self.tester.doc.translation_table[f'{string_menu}']['en']
                    if index ==0:
                        img = self.grab_image(-4)   #
                    else:
                        img = self.grab_image(-6)   #
                    
                    self.compare_text(f'Start | stop string_name = {string_menu} Lang = {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_start_stop[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                self.tester.device.touch[94].push() # start | stop
                self.tester.device.touch[3].slide(
                repeat=5, scroll_rotate=False, scroll_direction=True, slide_speed='slow'
                )
            elif menu_string =='PLUS_MENU_REMOVE_STEAM_TITLE':
                view_menu_plus = 'remove_steam'
                all_string_menu = [
                    'PLUS_MENU_REMOVE_STEAM_TITLE',
                    'PLUS_MENU_REMOVE_STEAM_DESC',
                    'BUTTON_REMOVE_STEAM_NOW',
                    ['PLUS_MENU_REMOVE_STEAM_AUTOMATIC_TITLE','PLUS_MENU_REMOVE_STEAM_AUTOMATIC_DESC'],
                    ]
                view_remove_steam = [
                    "text",
                    "description_0",
                    "description_1",
                    "description_2"
                ]
                self.tester.device.touch[95].push() # remove steam
                for index, string_menu in enumerate(all_string_menu):
                    if isinstance(string_menu, list):
                        key1, key2 = string_menu
                        string = (
                            self.tester.doc.translation_table[key1][lang] + " " +
                            self.tester.doc.translation_table[key2][lang]
                        )
                        string_en = (
                            self.tester.doc.translation_table[key1]['en'] + " " +
                            self.tester.doc.translation_table[key2]['en']
                        )
                    else:
                        string= self.tester.doc.translation_table[f'{string_menu}'][lang]
                        string_en = self.tester.doc.translation_table[f'{string_menu}']['en']
                    if index == 0:
                        img = self.grab_image(-3)   #
                    else:
                        img = self.grab_image(-7)   #
                    self.compare_text(f'Remove steam string_name = {string_menu} Lang = {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_remove_steam[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                    
                self.tester.device.touch[95].push() # remove steam
            elif menu_string =='PLUS_MENU_PREHEAT_FAST_PREHEAT_TITLE':
                view_fast_preheat = [
                    "text0",
                    "text1",
                    "description_0",
                    "description_1",
                ]
                view_menu_plus = 'fast_preheat'
                all_string_menu = [
                    'PLUS_MENU_PREHEAT_TITLE',
                    'PLUS_MENU_PREHEAT_TITLE',
                    'PLUS_MENU_PREHEAT_PREHEAT_DESC',
                    ['PLUS_MENU_PREHEAT_FAST_PREHEAT_TITLE','PLUS_MENU_PREHEAT_FAST_PREHEAT_DESC']
                    ]
                self.tester.device.touch[96].push() # preheat
                for index, string_menu in enumerate(all_string_menu):
                    if isinstance(string_menu, list):
                        key1, key2 = string_menu
                        string = (
                            self.tester.doc.translation_table[key1][lang] + " " +
                            self.tester.doc.translation_table[key2][lang]
                        )
                        string_en = (
                            self.tester.doc.translation_table[key1]['en'] + " " +
                            self.tester.doc.translation_table[key2]['en']
                        )
                        string_name = f"{key1}_{key2}"
                    else:
                        string = self.tester.doc.translation_table[string_menu][lang]
                        string_en = self.tester.doc.translation_table[string_menu]['en']
                        string_name = string_menu
                    if index == 0:
                        img = self.grab_image(-4)   #
                    else:
                        img = self.grab_image(-6)   #
                    self.compare_text(f'Fast preheat {string_name} {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_fast_preheat[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                self.tester.device.touch[96].push() # preheat
            elif menu_string =='PLUS_MENU_TRAYS_TITLE':
                view_number_of_trays = [
                    "text0",
                    "description_0",
                    "level_0",
                    "level_1",
                    "level_2"
                ]
                view_menu_plus = 'number_of_trays'
                all_string_menu = [
                    'PLUS_MENU_TRAYS_TITLE',
                    'PLUS_MENU_TRAYS_DESC',
                    'PLUS_MENU_TRAYS_1',
                    'PLUS_MENU_TRAYS_2',
                    'PLUS_MENU_TRAYS_MULTIPLE',
                    ]
                self.tester.device.touch[97].push() # trays
                for index, string_menu in enumerate(all_string_menu):
                    string=  self.tester.doc.translation_table[f'{string_menu}'][lang]
                    string_en = self.tester.doc.translation_table[f'{string_menu}']['en']
                    if index ==0:
                        img = self.grab_image(-4)   #
                    else:
                        img = self.grab_image(-6)   #
                    self.compare_text(f'Menu trays string_name = {string_menu} Lang = {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_number_of_trays[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                self.tester.device.touch[97].push() # trays    
            elif menu_string =='PLUS_MENU_FOOD_PROBE_TITLE':
                view_plus_menu_probe = [
                    "text0",
                    "text1",
                    "description_0",
                    "probe_0",
                    "probe_1"
                ]
                view_menu_plus = 'plus_menu_probe'
                all_string_menu = [
                    'PLUS_MENU_FOOD_PROBE_TITLE',
                    'PLUS_MENU_FOOD_PROBE_FEATURE_TITLE',
                    'PLUS_MENU_FOOD_PROBE_DESC',
                    'PLUS_MENU_FOOD_PROBE_POSITION_INFO_TITLE',
                    'PLUS_MENU_FOOD_PROBE_TEMPERATURE_GUIDE_TITLE',
                    ]
                self.tester.device.touch[97].push() # food probe
                for index, string_menu in enumerate(all_string_menu):
                    string=  self.tester.doc.translation_table[f'{string_menu}'][lang]
                    string_en = self.tester.doc.translation_table[f'{string_menu}']['en']
                    img = self.grab_image(-4)   #
                    self.compare_text(f'Food probe string_name = {string_menu} Lang = {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_plus_menu_probe[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                self.tester.device.touch[97].push() # food probe
            elif menu_string =='PLUS_MENU_RESTING_TITLE':
                view_resting_gratin = [
                    "text0",
                    "description_0"
                ]
                view_menu_plus = 'resting_gratin'
                all_string_menu = [
                    'PLUS_MENU_RESTING_TITLE',
                    'POP_AUTO_REST2_DESC',
                    ]
                self.tester.device.touch[97].push() # resting
                for index, string_menu in enumerate(all_string_menu):
                    string=  self.tester.doc.translation_table[f'{string_menu}'][lang]
                    string_en = self.tester.doc.translation_table[f'{string_menu}']['en']
                    if index ==0:
                        img = self.grab_image(-3)   #
                    else:
                        img = self.grab_image(-6)   #
                    self.compare_text(f'Resting string_name = {string_menu} Lang = {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_resting_gratin[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                self.tester.device.touch[97].push() # resting
            elif menu_string =='PLUS_MENU_ADD-STEAM_TITLE':
                view_steam_moisture = [
                    "text0",
                    "description_0"
                ]
                view_menu_plus = 'steam_moisture'
                all_string_menu = [
                    'PLUS_MENU_ADD-STEAM_TITLE',
                    'PLUS_MENU_ADD-STEAM_DESC',
                    ]
                self.tester.device.touch[97].push() # add steam
                for index, string_menu in enumerate(all_string_menu):
                    string=  self.tester.doc.translation_table[f'{string_menu}'][lang]
                    string_en = self.tester.doc.translation_table[f'{string_menu}']['en']
                    img = self.grab_image(-6)   #
                    self.compare_text(f'Add steam string_name = {string_menu} Lang = {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_steam_moisture[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                self.tester.device.touch[97].push() # add steam
            elif menu_string =='PLUS_MENU_REDUCE_MOISTURE_TITLE':
                view_steam_moisture = [
                    "text0",
                    "description_0"
                ]
                view_menu_plus = 'steam_moisture'
                all_string_menu = [
                    'PLUS_MENU_REDUCE_MOISTURE_TITLE',
                    'PLUS_MENU_REDUCE_MOISTURE_DESC',
                    ]
                self.tester.device.touch[97].push() # add steam
                for index, string_menu in enumerate(all_string_menu):
                    string=  self.tester.doc.translation_table[f'{string_menu}'][lang]
                    string_en = self.tester.doc.translation_table[f'{string_menu}']['en']
                    if index ==0:
                        img = self.grab_image(-3)   #
                    else:
                        img = self.grab_image(-6)   #
                    self.compare_text(f'Reduce moisture string_name = {string_menu} Lang = {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_steam_moisture[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                self.tester.device.touch[97].push() # add steam
            elif menu_string =='PLUS_MENU_GRATIN_TITLE':
                view_resting_gratin = [
                    "text0",
                    "description_0"
                ]
                view_menu_plus = 'resting_gratin'
                all_string_menu = [
                    'PLUS_MENU_GRATIN_TITLE',
                    'PLUS_MENU_GRATIN_DESC',
                    ]
                self.tester.device.touch[97].push() # resting
                for index, string_menu in enumerate(all_string_menu):
                    string=  self.tester.doc.translation_table[f'{string_menu}'][lang]
                    string_en = self.tester.doc.translation_table[f'{string_menu}']['en']
                    if index ==0:
                        img = self.grab_image(-3)   #
                    else:
                        img = self.grab_image(-6)   #
                    self.compare_text(f'Resting string_name = {string_menu} Lang = {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_resting_gratin[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                self.tester.device.touch[97].push() # resting
            elif menu_string =='PLUS_MENU_ADD-STAGE_TITLE':
                continue
            elif menu_string =='PLUS_MENU_SAVE_TITLE':
                view_save = [
                    "text0",
                    "description_0"
                ]
                view_menu_plus = 'save'
                all_string_menu = [
                    'PLUS_MENU_SAVE-PROGRAM_TITLE',
                    'PLUS_MENU_SAVE-PROGRAM_DESC',
                    ]
                self.tester.device.touch[97].push() # save
                for index, string_menu in enumerate(all_string_menu):
                    string= self.tester.doc.translation_table[f'{string_menu}'][lang]
                    string_en = self.tester.doc.translation_table[f'{string_menu}']['en']
                    if index == 0:
                        img = self.grab_image(-3)   #
                    else:
                        img = self.grab_image(-6)   #
                    self.compare_text(f'Save string_name = {string_menu} Lang = {lang}',self.crop_image(img,[f"{view_menu_plus}", f"{view_save[index]}"]),string,
                                    string_en,language=lang,threshold=0.9)
                self.tester.device.touch[97].push() # save
        if lang_index == 0 and TEST_LANG_ONE:
            break
class AutoTest:
    model: str
    def Steam_translation(self):
        if 'SS' in self.tester.doc.model.name:
            self.standby_mode()
            self.find_menu('HOME_STEAM')
            check_prerunning_translation(self,comboSystem=True,program='Steam')
            self.set_language_manual('en')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have steam program", report_create=20)
    
    def Combi_steam_translation(self):
        if 'MF_SS' in self.tester.doc.model.name:
            self.standby_mode()
            self.find_menu('HOME_COMBI1')
            check_prerunning_translation(self,comboSystem=True,program='Combi Steam')
            self.set_language_manual('en')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have combi steam program", report_create=20)
    
    def Oven_translation(self):
        if 'MF' in self.tester.doc.model.name:    
            self.standby_mode()
            self.find_menu('HOME_OVEN')
            check_prerunning_translation(self,comboSystem=False,program='Oven')
            self.set_language_manual('en')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have oven program", report_create=20)   
    
    def Combi_microwave_translation(self):
        if 'MF' in self.tester.doc.model.name and 'MW' in self.tester.doc.model.name:
            self.standby_mode()
            self.find_menu('HOME_COMBI2')
            check_prerunning_translation(self,comboSystem=True,program='Combi Microwave')
            self.set_language_manual('en')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have combi microwave program", report_create=20)   

    def Microwave_translation(self):
        if 'MW' in self.tester.doc.model.name:
            self.standby_mode()
            self.find_menu('HOME_MICROWAVE')
            check_prerunning_translation(self,comboSystem=False,program='Microwave')
            self.set_language_manual('en')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have microwave program", report_create=20)   

    def Non_food_translation(self):
        program = 'Non-food'
        self.standby_mode()
        self.find_menu('EXTRAS_NONFOOD')
        programCombo = ['Oshibori'] # must be list
        buttonStart = 85  # start with button in extra menu
        check_prerunning_translation_extra(self,programCombo,program,buttonStart)
        self.set_language_manual('en')
    
    def Warming_translation(self):
        program ="Warming"
        self.standby_mode()
        self.find_menu('EXTRAS_WARMING')
        programCombo = ['HotAir+SteamReheat'] # must be list
        check_prerunning_translation_extra(self,programCombo,program)
        self.set_language_manual('en')

    def Preserving_translation(self):
        program ="Preserving"
        self.standby_mode()
        self.find_menu('EXTRAS_PRESERVING')
        programCombo = [None] # must be list
        check_prerunning_translation_extra(self,programCombo,program)
        self.set_language_manual('en')

    def Cool_down_translation(self):
        self.standby_mode()
        self.find_menu('EXTRAS_COOL')
        system_program = 'FastCool'
        self.text_name(f"Check first screen system translation{system_program}", report_create=10)
        ###################first screen
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(lang_index)
        
            #img = self.grab_image(1)
            #self.compare_text(f'Back button {system_program} {lang}',self.crop_image(img,["program_text", "back_stop"]),self.tester.doc.translation_table[f'BUTTON_BACK'][lang],
            #                        self.tester.doc.translation_table[f'BUTTON_BACK']['en'],language=lang)
            #self.compare_text(f'Home button {system_program} {lang}',self.crop_image(img,["program_text", "home"]),self.tester.doc.translation_table[f'BUTTON_HOME'][lang],
            #                        self.tester.doc.translation_table[f'BUTTON_HOME']['en'],language=lang)
            img = self.grab_image(-5)
            system = self.normalize_mode(system_program)
            self.compare_text(f'SYSTEM_TITLE {system_program} {lang}',self.crop_image(img,["program_text", "system_down"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang],
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'],language=lang,threshold=0.85)
            if lang_index == 1 and TEST_LANG_ONE:
                break
            
        # go to info
        self.tester.device.touch[49].push(1)  # system text open
        ################### second screen
        self.text_name(f"Check second system info translation {system_program}", report_create=10)
        #SYSTEM_RECOMMENDATION_HOT_AIR
        #SYSTEM_DESCRIPTION_HOT_AIR
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(lang_index)
            img = self.grab_image(-5)
            self.compare_text(f'SYSTEM_TITLE {system_program} {lang}',self.crop_image(img,["program_text", "system_up"]),self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}'][lang],
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'],language=lang)
            string = (
                            self.tester.doc.translation_table[f'SYSTEM_RECOMMENDATION_{system}'][lang] + "\n\n" +
                            self.tester.doc.translation_table[f'SYSTEM_DESCRIPTION_{system}'][lang]
                        )
            string_en = (
                self.tester.doc.translation_table[f'SYSTEM_RECOMMENDATION_{system}']['en'] + "\n\n" +
                self.tester.doc.translation_table[f'SYSTEM_DESCRIPTION_{system}']['en']
            )
            self.tester.device.touch[1].slide(repeat=2, scroll_rotate=True, scroll_direction=True, slide_speed='normal')
            self.tester.device.touch[1].slide(repeat=2, scroll_rotate=False, scroll_direction=True, slide_speed='slow')
            img = self.grab_image(-4)
            self.compare_text(f'Info screen {system} {lang}',self.crop_image(img,["program_text", "info_text"]),string,
                                string_en,language=lang,threshold=0.9)
            if lang_index == 5 and TEST_LANG_ONE:
                break
        self.tester.device.touch[50].push(1)  # system text close
        self.tester.device.touch[30].push()  # program back
        self.set_language_manual('en')

    def Defrost_translation(self):
        program ="Defrost"
        self.standby_mode()
        self.find_menu('EXTRAS_DEFROST')
        programCombo = ['SteamDefrost']
        check_prerunning_translation_extra(self,programCombo,program)
        self.set_language_manual('en')
    
    def Idle_menu_translation(self):
        self.standby_mode()
        self.tester.device.touch[20].push(1)  #
        menu_string_all = self.find_menu_elements('Standby',xml_file=file_path,model_code = self.elements_model_code(),go_to_menu = False)[1:][:-1]
        if len(menu_string_all) == 1:# menu  M10
            check_idle_extra_menu_translation(self,menu_string_all)
        elif len(menu_string_all) == 3: # menu all M17
            check_idle_extra_menu_translation(self,menu_string_all,view_menu='idle_text_steam')
        elif len(menu_string_all) == 5: # menu all M3
            check_idle_extra_menu_translation(self,menu_string_all,view_menu='idle_text')
        self.set_language_manual('en')
    
    def Extra_menu_translation(self):
        self.standby_mode()
        self.find_menu('EXTRAS')
        menu_string_all = self.find_menu_elements('EXTRAS',xml_file=file_path,model_code = self.elements_model_code(),go_to_menu = False)
        check_idle_extra_menu_translation(self,menu_string_all,view_menu='extra_text_normal')
        self.set_language_manual('en')
    
    def Plus_menu_translation(self):
        self.standby_mode()
        self.find_menu('HOME_OVEN')
        plus_menu_all = self.tester.doc.create_plus_menu()
        check_plus_menu_translation(self,plus_menu_all)
        self.set_language_manual('en')
    
    def Reheat_programs_recipes(self):
        self.standby_mode()
        lang ='en'
        self.set_language_manual(lang)  
        self.find_menu('EXTRAS_WARMING')
        #self.tester.device.touch[85].push()  # go to program reheat programs
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(lang_index)
            menu_auto_recipes(self,lang,menu_check='node',recipes_name='REHEAT')
    
    def Drying_programs_recipes(self):
        self.standby_mode()
        lang ='en'
        self.set_language_manual(lang)  
        self.find_menu('EXTRAS_PRESERVING')
        #self.tester.device.touch[85].push()  # go to program reheat programs
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(lang_index)
            menu_auto_recipes(self,lang,menu_check='node',recipes_name='DEHYDRATION')
    
    def Defrost_programs_recipes(self):
        self.standby_mode()
        lang ='en'
        self.set_language_manual(lang)  
        self.find_menu('EXTRAS_DEFROST')
        #self.tester.device.touch[85].push()  # go to program reheat programs
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(lang_index)
            menu_auto_recipes(self,lang,menu_check='node',recipes_name='DEFROST')


def generate_language_tests(all_models, all_function, class_name):

    def method_generator(function_name: str) -> MethodType:
        def auto_test(obj: AutoTest) -> None:
            if hasattr(obj, function_name):
                getattr(obj, function_name)()
            else:
                raise AttributeError(f"{obj.__class__.__name__} has no method '{function_name}'")
        return auto_test

    # Add methods like , auto_function_zh_TW, etc.
    # Now set up classes
    module = get_module(__name__)
    for index, model in enumerate(all_models):
        if model in MODEL_SKIPPED_E:
            continue
        attributes = {
            "model": model,
            **get_parametrized_methods_array(
                method_generator, all_function, [[s.strip()] for s in all_function]
            ),
        }
        name_suffix = f"_{index}" if index >= 10 else ""
        test_case = create_test_case(
            f"M{eval(f'_Bio25Base.ModelE.{model}.value')}_{model}",
            attributes,
            (
                class_name,
                test_base_factory(eval(f"dc.ModelE.{model}"), dc.Brand.DEFAULT),
            ),
        )
        register_module_class(test_case, module)

generate_language_tests([model.name for model in _Bio25Base.ModelE],
                        function, AutoTest)
