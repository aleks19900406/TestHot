from typing import Dict, List
from enum import IntEnum
from dataclasses import dataclass
from collections import defaultdict
from time import time,sleep
from lib.stitcher import stitch_image_arrays
from tester.helpers.reader.engine import TesseractReader
@dataclass
class MenuState:
    """
    Holds all counters and flags that represent the current UI/menu state.
    This removes globals and centralizes mutable state.
    """
    main_counter: int = 0
    child_counter: int = 0
    child_child_counter: int = 0
    saved_main_text: str = ""
    saved_child_text: str = ""
    saved_child_child_text: str = ""
    # Signals and flags used across transitions
    child_flag: bool = False      # previously CHILD_FLAG
    flag_l2: bool = False         # indicates we are inside CHILD level
    flag_l3: bool = False         # indicates we are inside CHILD/CHILD level
    flag_l4: bool = False         # indicates we are inside CHILD/CHILD/CHILD level
    flag_check_main_text: bool = False  # previously FLAG_CHECK_MAINT_TEXT
    flag_check_childe_text: bool = False # previously FLAG_CHECK_CHILD_TEXT
    flag_check_childe_childe_text: bool = False # previously FLAG_CHECK_CHILD_CHILD_TEXT
    # Current child menu index (initially set by child_menu_start())
    child_menu: int = 0           # dynamically initialized
    child_menu_first: int = 0     # start value of child_menu, set once by menu_auto_recipes()
    # 'node' check node 
    # 'running' check node
    # 'prerunning' check node  
    check_auto_recipes: str = ''

def find_node(self,state: MenuState,recipes_name='AUTO_RECIPES'):
    #print('main_state',state.main_counter,'child_counter',state.child_counter ,'child_child_counter',state.child_child_counter)
    button_press = state.child_counter + state.child_child_counter
    if button_press > 4:
        child_button = 4
    else:
        child_button = button_press-1
    #img = self.grab_image(-8) 
    #self.compare_text(f'Check all screen ',self.crop_image(img,[f"display", f"all"]),
    #                                  'all',threshold=0.9)
    # go to the node
    if recipes_name == 'AUTO_RECIPES':
        self.tester.device.touch[110+state.main_counter-1].push()  # main button press
    else:
        self.tester.device.touch[85].push()  # go to program reheat programs 
    self.tester.device.touch[114+child_button].push()  # child button press

def convert_time(time_str):
    minutes, seconds = time_str.split(":")
    minutes_int = int(minutes)

    if minutes_int == 0:
        return f"{seconds}:00"
    elif minutes_int < 10:
        return f"{minutes_int:02d}:{seconds}"
    else:
        return time_str

_TESSERACT_READER = None

def image_to_text(image_arr,lang ='EN'):
    # the reader is created only once, it is called many times per node
    global _TESSERACT_READER
    if _TESSERACT_READER is None:
        _TESSERACT_READER = TesseractReader(preprocessing=True)
    text_proc = _TESSERACT_READER.get_text(image_arr,lang)
    return text_proc

def change_time_format(time_str: str) -> str:
    """
    Convert HH:MM to 00:HH if minutes == 00.
    Otherwise, return time unchanged.

    Examples:
    15:00 -> 00:15
    01:05 -> 01:05
    """
    hours, minutes = time_str.split(":")
    hours = int(hours)
    minutes = int(minutes)

    if minutes == 0 and hours > 8:
        return f"00:{hours:02d}"
    elif hours <= 8:
        return f"{hours:02d}:{minutes:02d}"
    
    return time_str

def running_menu(self,node_name,read_string,state: MenuState,recipes_name='AUTO_RECIPES'):
    node_name = f"N{int(node_name[1:]):03d}"
    system_heaters = self.digital_box_heaters()
    self.text_name(f"Check auto recipes running menu temp/time/heaters node = {node_name} name = {read_string}", report_create=5)
    ### check pre running menu node time if device is in the right menu
    self.tester.device.button[1].push() # run program
    self.tester.das.set_pwm2 = (350, 50) # oven fan speed
    img = self.grab_image(-8) 
    self.compare_text(f'Pre running programs node and method {node_name}',self.crop_image(img,[f"program_text", f"system_down"]),
                                      read_string,threshold=0.9)
    try:
        if self.tester.doc.dish_parameters(node_name)[-4][0] in ['FP2','FP']:
            time_doc = self.tester.doc.dish_parameters(node_name)[-3][0][0]
            sleep(2)
            #self.tester.device.touch[123].push() # confirm ok grill plate
        else:   
            time_doc = self.tester.doc.dish_parameters(node_name)[-3][1][0]
    except Exception:
        time_doc = self.tester.doc.dish_parameters(node_name)[-3][0][0]
    if time_doc.startswith("0"): # # Remove the first character (the first '0') from the string
        time_doc = time_doc[1:]

    time_area = self.get_time_area(node_name)
    if time_area == 'time1':
        img = self.grab_image(-9) 
    self.compare_text(f'Pre running time {node_name} {time_area}',self.crop_image(img,[f"pre_running", f"{time_area}"]),time_doc,compare_number=True)
    self.tester.das.digital_out[self.switch('DOOR')] = 0
    self.tester.device.button[1].push() # Go to running
    sleep(3)
    self.tester.device.touch[125].push()  #place food yes
    self.tester.das.set_pwm2 = (350, 50) # oven fan speed
    self.steam_open_door()
    sleep(2)
    if self.tester.doc.dish_parameters(node_name)[-4][0] in ['FP2','FP']:
        sleep(2)
        self.tester.device.touch[123].push()
    img = self.grab_image(-3)
    try:
        time_doc_running =  self.tester.doc.dish_parameters(node_name)[-3][1][1][0]
        if time_doc_running[1] == ':': # if program time is < 60min
            time_doc_running = '0' + time_doc_running
    except Exception:
        time_doc_running =  self.tester.doc.dish_parameters(node_name)[-3][0][1][0]
        if time_doc_running[1] == ':': # if program time is < 60min
            time_doc_running = '0' + time_doc_running
        
    if self.tester.doc.dish_parameters(node_name)[-4][0] == 'P': # check if program started with preheat
        self.tester.das.digital_out[self.switch('DOOR')] = 1
        sleep(3)
        self.compare_text(f'Running time preheat {node_name}',self.crop_image(img,[f"running", "time"]),convert_time(time_doc),compare_number=True)
    else:
        self.compare_text(f'Running time {node_name}',self.crop_image(img,[f"running", "time"]),time_doc_running,compare_number=True)
        self.tester.das.digital_out[self.switch('DOOR')] = 1
    sleep(5)
    try:
        temp_doc =  str(self.tester.doc.dish_parameters(node_name)[-1][1][0])
    except Exception:
        temp_doc =  str(self.tester.doc.dish_parameters(node_name)[-1][0][0])
    if temp_doc.startswith('L'):
        temp_doc = temp_doc[1:]
    if self.tester.doc.dish_parameters(node_name)[-2][0] in ['CSM','CSL','CSH','ULH']:
        if self.tester.doc.dish_parameters(node_name)[-2][0] not in ['PS','S']:
            self.compare_text(f'Running temp {node_name}',self.crop_image(img,[f"running", f"temp_combo"]),temp_doc,compare_number=True)
        if self.tester.doc.dish_parameters(node_name)[-2][0] in ['CSL']:
            humidity= '20'
        elif self.tester.doc.dish_parameters(node_name)[-2][0] in ['CSM']:
            humidity= '40'
        elif self.tester.doc.dish_parameters(node_name)[-2][0] in ['CSH']:
            humidity= '60'
        elif self.tester.doc.dish_parameters(node_name)[-2][0] in ['ULH']:
            humidity= '100'
        self.compare_text(f'Running moister {node_name}',self.crop_image(img,[f"running", f"moist_power"]),humidity,compare_number=True)
    elif self.tester.doc.dish_parameters(node_name)[-2][0]  in ['PS','S']:
        self.compare_text(f'Running temp {node_name}',self.crop_image(img,[f"running", f"temp_combo"]),temp_doc,compare_number=True)
        self.compare_text(f'Running moister {node_name}',self.crop_image(img,[f"running", f"moist_power"]),'100',compare_number=True)
    elif self.tester.doc.dish_parameters(node_name)[-2][0] in ['MW']:
        self.compare_text(f'Running power {node_name}',self.crop_image(img,[f"running", f"microwave"]),temp_doc,compare_number=True)
    elif self.tester.doc.dish_parameters(node_name)[-4][0] in ['FP2','FP']:
        self.compare_text(f'Running temp {node_name}',self.crop_image(img,[f"running", f"temp_grill"]),temp_doc,compare_number=True)
    else:
        self.compare_text(f'Running temp {node_name}',self.crop_image(img,[f"running", f"temp"]),temp_doc,compare_number=True)

    ####################################################################################################
    if  self.tester.doc.dish_parameters(node_name)[-2][0] in ['PS','S']:
        sleep(60)  # wait to steam heater on
    
    if self.tester.doc.dish_parameters(node_name)[-4][0] == 'P': # check if program started with preheat
        self.check_all_heaters(self.tester.doc.dish_parameters(node_name)[-2][0], system_heaters,'Preheat')  # check preheat heaters
    else:
        self.check_all_heaters(self.tester.doc.dish_parameters(node_name)[-2][0], system_heaters,self.tester.doc.dish_parameters(node_name)[-2][0])  # check heaters
    
    self.raise_temperature_to_setpoint(20)
    self.tester.device.touch[30].push() # stop
    sleep(1)
    self.tester.device.touch[90].push() # stop program
    sleep(3)
    self.tester.device.touch[92].push()  # remove steam cancel
    sleep(2)
    self.tester.device.touch[92].push()  # remove steam cancel
    sleep(2)
    self.tester.device.touch[29].push() # home
    self.tester.das.set_pwm2 = (0, 50) # oven fan speed
    self.tester.das.digital_out[self.switch('DOOR')] = 0
    self.tester.das.digital_out[self.switch('TANK')] = 0 # tank close
    self.tester.das.digital_out[self.switch('W_OPEN')] = 1
    self.tester.das.digital_out[self.switch('W_CLOSE')] = 0
    ######################################################################################################
    self.standby_mode(steam_reduct=True)
    self.set_temp_PT1000(15) # set temp to 20
    self.tester.das.digital_out[self.switch('DOOR')] = 1
    self.set_language_manual('en')  
    if recipes_name == 'AUTO_RECIPES': 
        self.find_menu('EXTRAS_AUTO')
    elif recipes_name == "REHEAT":
        self.find_menu('EXTRAS_WARMING')
    elif recipes_name == 'DEHYDRATION':
        self.find_menu('EXTRAS_PRESERVING')
    elif recipes_name == "DEFROST":
        self.find_menu('EXTRAS_DEFROST')
    find_node(self,state,recipes_name)
        

def check_prerunning_info(self,node_name,read_string,state,lang):
    # first image
    # AUTO_PROGRAM_LEVEL_TITLE
    # AUTO_PROGRAM_ACCESSORIES_TITLE
    # AUTO_PROGRAM_CONT_00
    # grab first screen
    ################################b
    string_accessories = self.tester.doc.translation_table[f'AUTO_PROGRAM_ACCESSORIES_TITLE'][lang]
    string_accessories_en = self.tester.doc.translation_table[f'AUTO_PROGRAM_ACCESSORIES_TITLE']['en']
    number = int(node_name[1:])   # get number
    node_name_convert = f"N{number:03d}"
    self.text_name(f"Check auto recipes pre running temp/time/info node={node_name} name= {read_string} {lang} // {self.tester.doc.dish_parameters(node_name_convert)[1]} en", report_create=20)
    cont_number = self.tester.doc.dish_parameters(node_name_convert)[6]
    string_cont = self.tester.doc.translation_table[f'AUTO_PROGRAM_{cont_number}'][lang]
    string_cont_en = self.tester.doc.translation_table[f'AUTO_PROGRAM_{cont_number}']['en']
    string_level = self.tester.doc.translation_table[f'AUTO_PROGRAM_LEVEL_TITLE'][lang]
    string_level_en = self.tester.doc.translation_table[f'AUTO_PROGRAM_LEVEL_TITLE']['en']
    # grab first sceen pre running mode
    img = self.grab_image(-6)
    self.compare_text(f'Pre running  info text AUTO_PROGRAM_ACCESSORIES_TITLE',self.crop_image(img,[f"auto_recipes_info", f"accessories"]),string_accessories,string_accessories_en,language=lang,threshold=0.9)
    self.compare_text(f'Pre running  info cont AUTO_PROGRAM_CONT_{cont_number[-2:]}',self.crop_image(img,[f"auto_recipes_info", f"cont_name"]),string_cont,string_cont_en,language=lang,threshold=0.9)
    self.compare_text(f'Pre running  info level AUTO_PROGRAM_LEVEL_TITLE',self.crop_image(img,[f"auto_recipes_info", f"level"]),string_level,string_level_en,language=lang,threshold=0.9)
    
    self.tester.device.touch[10].slide(repeat=20, scroll_rotate=False, scroll_direction=True, slide_speed='slow') # slide down to get temp and time recipes info
    # grep temp and time for all steps
    recipes_step = len(self.tester.doc.dish_parameters(node_name_convert)[-3][0][1]) # get number of steps in the recipe
    img = self.grab_image(-8)
    for count in range(0,recipes_step):
        if len(self.tester.doc.dish_parameters(node_name_convert)[-3]) == 3:
            #print(self.tester.doc.dish_parameters(node_name_convert)[-3][1],"###",self.tester.doc.dish_parameters(node_name_convert)[-3][1][1][count],self.tester.doc.dish_parameters(node_name_convert)[-1][1][count])
            doc_temp = f'{self.tester.doc.dish_parameters(node_name_convert)[-1][1][count]}°C'
            doc_time = self.tester.doc.dish_parameters(node_name_convert)[-3][1][1][count]
            string_intensity = self.tester.doc.translation_table[f'PROGRAM_GRILL-PLATE_INTENSITY'][lang]
            if str(self.tester.doc.dish_parameters(node_name_convert)[-1][1][count])[0] == "L" and self.tester.doc.dish_parameters(node_name_convert)[-4][0] not in ['FP2','FP']:
                doc_temp =str(self.tester.doc.dish_parameters(node_name_convert)[-1][1][count])[1:]
                doc_temp = f"{doc_temp} {string_intensity}"
            elif  self.tester.doc.dish_parameters(node_name_convert)[-4][0] in ['FP2','FP']:
                doc_temp = f""
                doc_time = self.tester.doc.dish_parameters(node_name_convert)[-3][1][0]
                self.compare_text(f'Pre running info temp step {count+1}',self.crop_image(img,[f"auto_recipes_info", f"temp{count}"]),f'{doc_temp}',threshold=0.9)
                self.compare_text(f'Pre running  info time step {count+1}',self.crop_image(img,[f"auto_recipes_info", f"time{count}"]),f'{change_time_format(doc_time)}',threshold=0.9)
                break
            elif self.tester.doc.dish_parameters(node_name_convert)[-4][0] == 'P':
                try:
                    doc_temp = f'{self.tester.doc.dish_parameters(node_name_convert)[-1][1][count+1]}°C'
                except IndexError:
                    doc_temp= '300°error'
                    pass
        else:
            #print(self.tester.doc.dish_parameters(node_name_convert)[-3][0],"###",self.tester.doc.dish_parameters(node_name_convert)[-3][0][1][count])
            doc_temp = f'{self.tester.doc.dish_parameters(node_name_convert)[-1][0][count]}°'
            doc_time = self.tester.doc.dish_parameters(node_name_convert)[-3][0][1][count]
            string_intensity = self.tester.doc.translation_table[f'PROGRAM_GRILL-PLATE_INTENSITY'][lang]
            if str(self.tester.doc.dish_parameters(node_name_convert)[-1][0][count])[0] == "L" and self.tester.doc.dish_parameters(node_name_convert)[-4][0] not in  ['FP2','FP']:
                doc_temp =str(self.tester.doc.dish_parameters(node_name_convert)[-1][0][count])[1:]
                doc_temp = f"{doc_temp} {string_intensity}"
            elif  self.tester.doc.dish_parameters(node_name_convert)[-4][0] in ['FP2','FP']:
                doc_temp = f""
                try:
                    doc_time = self.tester.doc.dish_parameters(node_name_convert)[-3][1][0]
                except IndexError:
                    doc_time = self.tester.doc.dish_parameters(node_name_convert)[-3][0][0]
                self.compare_text(f'Pre running info temp step {count+1}',self.crop_image(img,[f"auto_recipes_info", f"temp{count}"]),f'{doc_temp}',threshold=0.9)
                self.compare_text(f'Pre running  info time step {count+1}',self.crop_image(img,[f"auto_recipes_info", f"time{count}"]),f'{change_time_format(doc_time)}',threshold=0.9)
                break
            elif self.tester.doc.dish_parameters(node_name_convert)[-4][0] == 'P':
                try:
                    doc_temp = f'{self.tester.doc.dish_parameters(node_name_convert)[-1][0][count+1]}°'
                except IndexError:
                    doc_temp= '300°error'
                    pass
        # PROGRAM_GRILL-PLATE_INTENSITY
        self.compare_text(f'Pre running info temp step {count+1}',self.crop_image(img,[f"auto_recipes_info", f"temp{count}"]),f'{doc_temp}',threshold=0.9)
        self.compare_text(f'Pre running  info time step {count+1}',self.crop_image(img,[f"auto_recipes_info", f"time{count}"]),f'{change_time_format(doc_time)}',threshold=0.9)
    
    # get how my steps have recipes
    if self.tester.doc.dish_parameters(node_name_convert)[-4][0] not in ['FP2','FP']:
        try:
            step_number = len(self.tester.doc.dish_parameters(node_name_convert)[-3][1][1])
        except IndexError:
            step_number = len(self.tester.doc.dish_parameters(node_name_convert)[-3][0][1])
    else:
        step_number = 1
    
    if step_number == 1:
        y0_dif =  130
    elif step_number == 2:
        y0_dif = 200
    else:
        y0_dif = 280 #265
    # grab info ingredients and description use image stitching because of long text
    image_array = []
    grab_image_exposure = -6
    for repeat in range(10):
        self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
        img = self.grab_image(grab_image_exposure)
        img_crop = self.crop_image(img,[f"program_text", f"info_text"])
        image_array.append(img_crop)
        self.tester.device.setLanguages(self.tester.doc.languages.index('en'))
        img = self.grab_image(-7)
        img_next = self.crop_image(img,[f"display", f"next"])# img[320:370, 930:1020]
        #print(f'save image array {repeat}','#',image_to_text(image_arr=img_next,lang='EN'),"#",node_name,read_string)
        if image_to_text(image_arr=img_next,lang='EN') == "NEXT":
            #print("Found 'NEXT' text, breaking loop.")
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            self.tester.device.touch[10].slide(repeat=2, scroll_rotate=False, scroll_direction=True, slide_speed='normal') # recept down
            img = self.grab_image(grab_image_exposure)
            img_crop = self.crop_image(img,[f"program_text", f"info_text"])
            image_array.append(img_crop)
            break
        self.tester.device.touch[10].slide(repeat=2, scroll_rotate=False, scroll_direction=True, slide_speed='normal') # recept down
    result = stitch_image_arrays(image_array,duplicate_similarity_threshold=0.78) #duplicate_similarity_threshold=0.78
    height, width = result.shape[:2]
    #print("Y (height):", height)
    # AUTO_PROGRAM_DESCRIPTION_TITLE
    # AUTO_PROGRAM_INGREDIENTS_TITLE
    doc_ingredients =  self.tester.doc.translation_table[f'AUTO_PROGRAM_INGREDIENTS_TITLE'][lang] + self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_INGREDIENTS'][lang]
    doc_description =  self.tester.doc.translation_table[f'AUTO_PROGRAM_DESCRIPTION_TITLE'][lang] + self.tester.doc.translation_table[f'AUTO_PROGRAM_{node_name}_DESCRIPTION'][lang] + self.tester.doc.translation_table[f'BUTTON_NEXT'][lang]
    
    self.compare_text(f'Pre running info ingredients [AUTO_PROGRAM_INGREDIENTS_TITLE + AUTO_PROGRAM_{node_name}_INGREDIENTS]',self.crop_image(result,[f"auto_recipes_info", f"ingredients"],ydif1=y0_dif,ydif2=height),doc_ingredients,language=lang,threshold=0.85,show_text=False)
    self.compare_text(f'Pre running  info description [AUTO_PROGRAM_DESCRIPTION_TITLE + AUTO_PROGRAM_{node_name}_DESCRIPTION + BUTTON_NEXT] ',self.crop_image(result,[f"auto_recipes_info", f"description"],ydif1=y0_dif,ydif2=height),doc_description,language=lang,threshold=0.85,show_text=False)
    
    # go up to begin positions
    self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
    self.tester.device.touch[10].slide(repeat=5, scroll_rotate=True, scroll_direction=True, slide_speed='fast') # recept up
    self.tester.device.touch[30].push()

def prerunning_node_menu(self,lang,dict_string: Dict[str, List[str]],list_node_name: List[str],state: MenuState,check_state:str,recipes_name='AUTO_RECIPES') -> None:
    """
    Iterate over grouped node titles, print diagnostic info, simulate image grabbing,
    and emulate slider behavior based on group length.

    Args:
        dict_string (Dict[str, List[str]]): Dictionary where keys are grouping letters
        and values are lists of node titles.

    Returns:
        None: This function only prints output and does not return any value.
    """
    
    last_list = list(dict_string.values())[-1] if dict_string else None
    len_dict = len(dict_string)
    last_node = False
    exposure_change = False
    node_counter = 0
    for index_string, list_string in enumerate(dict_string.values()):
        node_len = len(list_string)
        if list_string is last_list:
            last_node = True
        #else:
            #print(list_string)
        img = self.grab_image(-9)
        for index_list, read_string in enumerate(list_string):
            if index_list in [2,5,8]:
                img = self.grab_image(-6) 
                exposure_change = True
            else:
                if exposure_change:
                    img = self.grab_image(-9) 
                    exposure_change= False
            if last_node:
                #print('first node---->',list_node_name[node_counter],'###',list_node_name)
                if index_list > 5: # down slider more the 5 node
                    if index_list - 6 == 0:
                        #print('-----down slider')
                        self.tester.device.touch[10].slide(repeat=12, scroll_rotate=False, scroll_direction=True, slide_speed="slow")
                    index = index_list-3
                else:
                    index = index_list
                if len_dict == 1:
                    if index_list > 5: # change image area
                        view_image = [f"auto_menu", f"node_down_big_{index}"]
                    else:
                        view_image = [f"auto_menu", f"node_up_{index}"]
                    node_push = self.get_area_image(view_image,xdif=150,ydif=10)
                    self.tester.device.touchPress(node_push)
                    if check_state == 'running':
                        running_menu(self,list_node_name[node_counter],read_string,state,recipes_name)
                    elif check_state == 'prerunning':
                        check_prerunning_info(self,list_node_name[node_counter],read_string,state,lang)
                    
                elif node_len <= 3: 
                    view_image = ["auto_menu", f"node_down_short_{index}"]
                    node_push = self.get_area_image(view_image,xdif=150,ydif=10)
                    self.tester.device.touchPress(node_push)
                    if check_state == 'running':
                        running_menu(self,list_node_name[node_counter],read_string,state,recipes_name)
                    elif check_state == 'prerunning':
                        check_prerunning_info(self,list_node_name[node_counter],read_string,state,lang)
                else:
                    if node_len > 5 and index_list < 5:
                        view_image = [f"auto_menu", f"node_up_{index}"]
                    else:
                        view_image = [f"auto_menu", f"node_down_big_{index}"]
                    node_push = self.get_area_image(view_image,xdif=150,ydif=10)
                    self.tester.device.touchPress(node_push)
                    if check_state == 'running':
                        running_menu(self,list_node_name[node_counter],read_string,state,recipes_name)
                    elif check_state == 'prerunning':
                        check_prerunning_info(self,list_node_name[node_counter],read_string,state,lang)
                    
            else:
                #print('last node---->',list_node_name[node_counter],'###',list_node_name)
                view_image = ["auto_menu", f"node_up_{index_list}"]
                node_push = self.get_area_image(view_image,xdif=150,ydif=10)
                self.tester.device.touchPress(node_push)
                if check_state == 'running':
                    running_menu(self,list_node_name[node_counter],read_string,state,recipes_name)
                elif check_state == 'prerunning':
                    check_prerunning_info(self,list_node_name[node_counter],read_string,state,lang)
                
            node_counter += 1
            self.report_progress(node_counter, len(list_node_name), f"{lang} {read_string}")
                    
        if not last_node:
            if node_len > 3:
                self.tester.device.touch[10].slide(repeat=22, scroll_rotate=False, scroll_direction=True, slide_speed="slow")
            else:
                if index_string % 2 == 0 and index_string != 0:
                    self.tester.device.touch[10].slide(repeat=12, scroll_rotate=False, scroll_direction=True, slide_speed="slow")
                else:
                    self.tester.device.touch[10].slide(repeat=13, scroll_rotate=False, scroll_direction=True, slide_speed="slow")

        #  back button if dictionary is not empty
    if dict_string:
        self.tester.device.touch[10].slide(repeat=3, scroll_rotate=True, scroll_direction=True, slide_speed="fast")
        self.tester.device.touch[30].push(delay=1)  # back button press

def compere_node_string(self,lang,dict_string: Dict[str, List[str]],list_node_name: List[str]) -> None:
    """
    Iterate over grouped node titles, print diagnostic info, simulate image grabbing,
    and emulate slider behavior based on group length.

    Args:
        dict_string (Dict[str, List[str]]): Dictionary where keys are grouping letters
        and values are lists of node titles.

    Returns:
        None: This function only prints output and does not return any value.
    """
    last_list = list(dict_string.values())[-1] if dict_string else None
    len_dict = len(dict_string)
    last_node = False
    exposure_change = False
    node_counter = 0
    for index_string, list_string in enumerate(dict_string.values()):
        node_len = len(list_string)
        if list_string is last_list:
            last_node = True
        #else:
            #print(list_string)
        img = self.grab_image(-9)
        for index_list, read_string in enumerate(list_string):
            if index_list in [2,5,8]:
                img = self.grab_image(-6) 
                exposure_change = True
            else:
                if exposure_change:
                    img = self.grab_image(-9) 
                    exposure_change= False
            if last_node:
                if index_list > 5: # down slider more the 5 node
                    if index_list - 6 == 0:
                        #print('-----down slider')
                        self.tester.device.touch[10].slide(repeat=12, scroll_rotate=False, scroll_direction=True, slide_speed="slow")
                        img = self.grab_image(-9)
                        #print('push button =',self.get_area_image([f"auto_menu", f"node_up_3"],xdif=150,ydif=50))
                    index = index_list-3
                else:
                    index = index_list
                if len_dict == 1:
                    if index_list > 5: # change image area
                        view_image = [f"auto_menu", f"node_down_big_{index}"]
                    else:
                        view_image = [f"auto_menu", f"node_up_{index}"]
                    image_state = self.compare_text(f' Auto programs node and method {list_node_name[node_counter]} node_up_{index}',self.crop_image(img,view_image),
                                        read_string,self.title_en,language=lang,threshold=0.9)
                    
                elif node_len <= 3: 
                    image_state = self.compare_text(f' Auto programs node and method {list_node_name[node_counter]} node_down_short_{index}',self.crop_image(img,[f"auto_menu", f"node_down_short_{index}"]),
                                      read_string,self.title_en,language=lang,threshold=0.9)
                  
                else:
                    if node_len > 5 and index_list < 5:
                        view_image = [f"auto_menu", f"node_up_{index}"]
                    else:
                        view_image = [f"auto_menu", f"node_down_big_{index}"]
                    image_state = self.compare_text(f' Auto programs node and method {list_node_name[node_counter]} node_down_big_{index}',self.crop_image(img,view_image),
                                      read_string,self.title_en,language=lang,threshold=0.9)
                    
            else:
                image_state = self.compare_text(f' Auto programs node and method {list_node_name[node_counter]} node_up_{index_list}',self.crop_image(img,[f"auto_menu", f"node_up_{index_list}"]),
                                      read_string,self.title_en,language=lang,threshold=0.9)
            
            self.list_image_state.append(image_state)
            node_counter += 1
            self.report_progress(node_counter, len(list_node_name), f"{lang} {read_string}")
                    
        if not last_node:
            if node_len > 3:
                self.tester.device.touch[10].slide(repeat=22, scroll_rotate=False, scroll_direction=True, slide_speed="slow")
            else:
                if index_string % 2 == 0 and index_string != 0:
                    self.tester.device.touch[10].slide(repeat=12, scroll_rotate=False, scroll_direction=True, slide_speed="slow")
                else:
                    self.tester.device.touch[10].slide(repeat=13, scroll_rotate=False, scroll_direction=True, slide_speed="slow")

        #  back button if dictionary is not empty
    if dict_string:
        self.tester.device.touch[10].slide(repeat=3, scroll_rotate=True, scroll_direction=True, slide_speed="fast")
        self.tester.device.touch[30].push(delay=1)  # back button press

def grab_node(self,node_name,lang:str, title: str, method: str, is_node: bool, CHILD_COUNTER: int,state: MenuState) -> int:
    """
    Handle node grabbing logic:
    - If it's a node, add its title to the node list.
    - If it's not a node, process the collected nodes, sort them, group them,
    and print diagnostic info. Also adjust CHILD_COUNTER if needed.

    Args:
        level (int): The current depth level in the hierarchy.
        title (str): The title of the current node.
        is_node (bool): True if the current item is a node, False otherwise.
        CHILD_COUNTER (int): Current child counter value.

    Returns:
        int: Updated CHILD_COUNTER value (capped at 4 if exceeded).
    """
    if is_node:
        # Collect node titles for later processing
        self.string_list.append(title)
        self.method_list.append(method)
        self.node_name_list.append(node_name)
    else:
        # Sort and group node titles
        dict_string,method_name = sort_and_join_node_and_method_new(self.string_list, self.method_list,self.node_name_list, language=lang)
        #print(40*'#')
        #print('string_list:', self.string_list)
        #print('dict:', dict_string)
        #print('Method_list',method_name)
        # Print grouped nodes and perform comparison logic
        if state.check_auto_recipes == 'node':
            compere_node_string(self,lang,dict_string,method_name)
        elif state.check_auto_recipes == 'running':
            prerunning_node_menu(self,lang,dict_string,method_name,state,state.check_auto_recipes)
        elif state.check_auto_recipes == 'prerunning':
            #print('checking prerunning recipes')
            prerunning_node_menu(self,lang,dict_string,method_name,state,state.check_auto_recipes)
        else:
            print ('Name of the state.check_auto_recipes is incorrect !!!',state.check_auto_recipes)
        # Clear node list for next batch
        self.string_list.clear()
        self.method_list.clear()
        self.node_name_list.clear()
        # Cap CHILD_COUNTER at 4 if it exceeds
        if CHILD_COUNTER > 4:
            #print(f'move display for one node up {CHILD_COUNTER}')
            self.tester.device.touch[10].slide(repeat=6, scroll_rotate=False, scroll_direction=True, slide_speed="slow")
            CHILD_COUNTER = 4

    return CHILD_COUNTER

def sort_and_join_node_and_method(string_list, method_list,node_name_list):
    """
    Combine node titles with their corresponding methods into a dictionary.

    Args:
        node_list (List[str]): List of node titles.
        method_list (List[Any]): List of methods corresponding to each node.

    Returns:
        Dict[str, Any]: Dictionary mapping each node title to its method.
    """
    combined_string_method = [f"{s} {m}" for s, m in zip(string_list, method_list)]
    
    combined = list(zip(combined_string_method, node_name_list))
    # sort by string and method
    combined.sort(key=lambda x: x[0])
    # unpack sorted lists
    sorted_string_method, sorted_node_name = zip(*combined)

    # create dict string with methods
    result = defaultdict(list)
    for node in sorted_string_method:
        key = node[0].upper()
        result[key].append(f"{node}")

    dict_string = dict(result)

    # just to check the aligned node_name
    sorted_node_name = list(sorted_node_name)

    return dict_string,sorted_node_name

def sort_and_join_node_and_method_new(string_list, method_list, node_name_list, language='en'):
    """
    Join string + method, then sort:
    1) by string name
    2) if string names are equal, by method name

    If method_list is None:
    - sort only by string_list
    - output contains only string names

    Returns:
        dict_string: grouped by first letter
        sorted_node_name: node names aligned with sorted output
    """

    # Uppercase ordering matches the observed Serbian recipe list on Elements.
    sort_key = str.upper if language.lower() == 'sr' else str.casefold

    if method_list is None:
        if len(string_list) != len(node_name_list):
            raise ValueError("string_list and node_name_list must have the same length.")

        combined = list(zip(string_list, node_name_list))
        combined.sort(key=lambda x: sort_key(str(x[0])))

        result = defaultdict(list)
        sorted_node_name = []

        for string_name, node_name in combined:
            first_char = str(string_name).strip()
            key = first_char[0].upper() if first_char else "#"

            result[key].append(str(string_name))
            sorted_node_name.append(node_name)

    else:
        if not (len(string_list) == len(method_list) == len(node_name_list)):
            raise ValueError("All input lists must have the same length.")

        combined = list(zip(string_list, method_list, node_name_list))
        combined.sort(key=lambda x: (sort_key(str(x[0])), sort_key(str(x[1]))))

        result = defaultdict(list)
        sorted_node_name = []

        for string_name, method_name, node_name in combined:
            joined = f"{string_name} {method_name}"

            first_char = str(string_name).strip()
            key = first_char[0].upper() if first_char else "#"

            result[key].append(joined)
            sorted_node_name.append(node_name)

    return dict(result), sorted_node_name

def child_menu_start(self) -> int:
    """
    Determine the starting offset/index for the child menu pager based on G1_* items.

    Args:
        doc: Object that provides auto_recipes() -> (list[str], list[Any])

    Returns:
        int: 0 if there are at least 4 items after 'G1_4', else 1.
             If 'G1_4' is not found, returns 1 by default.
    """
    recipes_list_G1 = []
    for index, (node, bake_method) in enumerate(zip(self.tester.doc.auto_recipes()[0],self.tester.doc.auto_recipes()[1])):
        parts = node.split("/")
        depth = len(parts)
        node_name = parts[-1]
        #print('node_name',node_name)
        is_node = node_name.startswith("N")
        if depth == 2:
            if not is_node:
                if node_name[0:2] == "G1":
                    #print("node",node_name)
                    recipes_list_G1.append(node_name)
                    
    try:
        index = recipes_list_G1.index('G1_4')
    except ValueError:
        return 1
    result = len(recipes_list_G1[index + 1:])

    return 0 if result >= 4 else 1

def get_title(self,node_name: str,language = 'en') -> str:
    """
    Retrieve the node title for a given node name from the translation table.

    Args:
        node_name (str): The name of the node.

    Returns:
        str: The node title corresponding to the node.
    """
    try:
        node_string = self.tester.doc.translation_table[f"AUTO_PROGRAM_{node_name}_TITLE"][language]
    except KeyError:
        node_string = f'Missing string AUTO_PROGRAM_{node_name}_TITLE {language}'
        
    return node_string

def get_title_en(self,node_name: str,) -> str:
    """
    Retrieve the node title for a given node name from the translation table.

    Args:
        node_name (str): The name of the node.

    Returns:
        str: The node title corresponding to the node.
    """
    try:
        node_string_en = self.tester.doc.translation_table[f"AUTO_PROGRAM_{node_name}_TITLE"]['en']
    except KeyError:
        node_string_en = f'Missing string AUTO_PROGRAM_{node_name}_TITLE en'
        
    return node_string_en

def get_method(self,method_name: str,language = 'en') -> str:
    """
    Retrieve the node title for a given node name from the translation table.

    Args:
        node_name (str): The name of the node.

    Returns:
        str: The node title corresponding to the node.
    """
    return self.tester.doc.translation_table[f"AUTO_PROGRAM_PREP_METHOD_{method_name}"][language]


class Level(IntEnum):
    """
    Enumerates the depth levels in the node path.
    This replaces magic numbers with descriptive names.
    """
    MAIN = 1
    CHILD = 2
    CHILD_CHILD = 3
    CHILD_CHILD_CHILD = 4

def is_node_name(node_name: str) -> bool:
    """
    Heuristic from original code: a 'node' is defined when the name starts with 'N'.
    If there's a more reliable metadata source, prefer that instead of name-based heuristic.
    """
    return node_name.startswith("N")

def node_parts(node: str):
    """
    Splits a path like 'A/B/C' and returns its depth and the last part (node name).
    """
    parts = node.split("/")
    return len(parts), parts[-1]

def clamp_child_menu(value: int) -> int:
    """
    Helper for clamping child menu value to a maximum of 2.
    This matches behavior seen in the original code.
    """
    return min(value, 2)

def on_close_deeper_levels(self,node_name,lang,state: MenuState, title: str,method, is_node: bool) -> None:
    """
    Handles closing deeper levels when transitioning back to MAIN.
    Mirrors the original logic where deeper menus are closed and
    a 'back button' action is logged.
    """
    # Close/commit the child level state via grab_node signal
    grab_node(self,node_name,lang,title,method, is_node, state.child_counter,state)

    # Clamp the child menu to 2 (as per original behavior)
    if state.child_menu > 2:
        state.child_menu = 2

    # If the deepest level was active, log closing its menu button
    if state.flag_l4:
        print(
            f"close child menu button child_child {state.child_menu}",
            state.child_counter,
            state.child_menu,
        )

    # Log generic back action
    #print("button back 1x", state.child_counter, state.flag_l4)
    self.tester.device.touch[30].push()  # back button press
    # Reset all level flags after closing
    state.flag_l2 = False
    state.flag_l3 = False
    state.flag_l4 = False

def handle_main(self,node_name: str, title: str, method: str, lang: str, is_node: bool, state: MenuState) -> None:
    """
    Processes nodes at MAIN level (depth == 1).
    Handles closing any active deeper levels and logs main-level actions.
    """

    # If any deeper level was active, close it before continuing
    if state.flag_l2 or state.flag_l3 or state.flag_l4:
        on_close_deeper_levels(self,node_name,lang,state, title,method, is_node)

    # Log main image capture and button
    #print(f"image grab main {node} {title} {state.main_counter}")
    if state.main_counter == 1 or state.main_counter == 3:
        img = self.grab_image(-8)
    else:
        img = self.grab_image(-9)
    #im_read= crop_image(img,  [f"auto_menu", f"main{state.main_counter}"])
    state.saved_main_text = title
    if state.check_auto_recipes == 'node':
        self.compare_text(f'Auto programs main {node_name}',self.crop_image(img,[f"auto_menu", f"main{state.main_counter}"]),
                                      title,self.title_en,language=lang,threshold=0.9)
    #print('reading from camera main menu',image_to_text(im_read),'==',title)
    
    self.tester.device.touch[110+state.main_counter].push()  # main button press
    if state.main_counter < 2:
        img = self.grab_image(-8)
        #im_read= crop_image(img,  ["auto_menu", "main_text"])
        #print('reading main text',image_to_text(im_read),'==',state.saved_main_text)
        if state.check_auto_recipes == 'node':
            self.compare_text(f'Auto programs main text ',self.crop_image(img,[f"auto_menu", f"main_text"]),
                                    state.saved_main_text,self.title_en,language=lang,threshold=0.9)

    # Prepare state for the next item
    state.main_counter += 1
    state.child_counter = 0
    state.flag_l2 = False
    state.flag_l3 = False
    state.flag_l4 = False
    state.flag_check_main_text = True

def handle_child(self,node_name: str, title: str, method: str, lang: str, is_node: bool, state: MenuState) -> None:
    """
    Processes nodes at CHILD level (depth == 2).
    Handles transitions from deeper levels, menu movement, and logging.
    """
    state.flag_l2 = True  # we are now in CHILD level

    # If deepest level was active before, mark that we need to adjust the child menu
    if state.flag_l4:
        state.child_flag = True

    # If a deeper level (L3 or L4) was active, commit/close it before proceeding
    if state.flag_l3 or state.flag_l4:
        state.child_counter = grab_node(self,node_name, lang, title,method, is_node, state.child_counter,state)
        state.flag_l3 = False
        state.flag_l4 = False

    area = "node" if is_node else "child"

    if area == "child":
        # Reset deeper counter when entering a child item
        state.child_child_counter = 0
        state.flag_check_childe_text = True
        # If we were previously in deepest level, adjust how the child menu is closed/moved
        if state.child_flag:
            state.child_counter = 0  # matches original behavior (no re-call to child_menu_start here)
            if state.child_menu == state.child_menu_first:
                #print("move display for one node down")
                #print(f"close child menu button 0", state.child_counter, state.child_menu)
                self.tester.device.touch[114].push()  # child button press
            else:
                # Clamp the menu index and log closing action
                if state.child_menu > 2:
                    state.child_menu = 2
                #print("move display for one node down")
                #print(
                #    f"close child menu button {state.child_menu}",
                #    state.child_counter,
                #    state.child_menu,
                #)
                #sleep(3)
                self.tester.device.touch[114+state.child_menu].push()  # child button press
            # Advance the menu and adjust counters as per original logic
            state.child_menu += 1
            state.child_counter = state.child_counter + state.child_menu
            state.child_flag = False


        # Log child image capture and button press
        state.saved_child_text = title
        #print(f"image grab child {node} {title} {state.child_counter}")
        img = self.grab_image(-8)
        #im_read= crop_image(img,  [f"auto_menu", f"child{state.child_counter}"])
        #print('reading from camera child menu',image_to_text(im_read),'==',title)
        if state.check_auto_recipes == 'node':
            self.compare_text(f'Auto programs child menu {node_name} child{state.child_counter}',self.crop_image(img,[f"auto_menu", f"child{state.child_counter}"]),
                                    title,self.title_en,language=lang,threshold=0.8)

        self.tester.device.touch[114+state.child_counter].push()  # child button press
        state.child_counter += 1
        state.flag_check_childe_text = True

    else:
        # area == "node": commit node selection at this level
        grab_node(self,node_name, lang, title, method, is_node, state.child_counter,state)

def handle_child_child(self,node_name: str, title: str, method: str,lang:str, is_node: bool, state: MenuState) -> None:
    """
    Processes nodes at CHILD/CHILD level (depth == 3).
    Handles closing deepest level when needed, calculates button presses, and logs actions.
    """
    state.flag_l3 = True  # we are now in CHILD/CHILD level

    # If deepest level (L4) was active, commit it before proceeding
    if state.flag_l4:
        grab_node(self,node_name, lang, title, method, is_node, state.child_counter + state.child_child_counter,state)
        state.flag_l4 = False

    area = "node" if is_node else "child_child"

    if area == "child_child":
        # Log image capture including both counters for clarity
        state.flag_check_childe_childe_text = True
        state.saved_child_child_text = title
        #print(
        #    f"image grab child {node} {title} "
        #    f"CHILD_COUNTER {state.child_counter} "
        #    f"CHILD_CHILD_COUNTER {state.child_child_counter}"
        #)
        # Compute the button index; clamp it to a maximum of 4 (as per original code)
        button_press = state.child_counter + state.child_child_counter
        if button_press > 4:
            button_press = 4
        #print(f"child_child button{button_press}")
        self.tester.device.touch[114+button_press].push()  # child button press
        state.child_child_counter += 1
        img = self.grab_image(-8)
        #im_read= crop_image(img,  ["auto_menu", "title"])
        #print('reading node path child_child',image_to_text(im_read),'==',f'|{state.saved_main_text}|{state.saved_child_text}|{state.saved_child_child_text}')
        if state.check_auto_recipes == 'node':
            self.compare_text(f'Auto programs child menu {node_name} child{state.child_counter}',self.crop_image(img,[f"auto_menu", f"title"]),
                                    f'|{state.saved_main_text}|{state.saved_child_text}|{state.saved_child_child_text}',self.title_en,language=lang,threshold=0.8)
    else: 
        if state.flag_check_childe_text:
            state.flag_check_childe_text = False
            img = self.grab_image(-8)
            #im_read= crop_image(img,  ["auto_menu", "title"])
            #print('reading node path child',image_to_text(im_read),'==',f'|{state.saved_main_text}|{state.saved_child_text}')
            if state.check_auto_recipes == 'node':
                self.compare_text(f'Auto programs child menu {node_name} child{state.child_counter}',self.crop_image(img,[f"auto_menu", f"title"]),
                                    f'|{state.saved_main_text}|{state.saved_child_text}',self.title_en,language=lang,threshold=0.8)
        # area == "node": commit node selection at this deeper level
        grab_node(self,node_name, lang, title, method, is_node, state.child_counter + state.child_child_counter,state)

def handle_child_child_child(self, node_name: str, title: str, method: str, lang: str, is_node: bool, state: MenuState) -> None:
    """
    Processes nodes at CHILD/CHILD/CHILD level (depth == 4).
    Simply marks we are in the deepest level and commits via grab_node(4, ...).
    """
    
    state.flag_l3 = False
    state.flag_l4 = True
    grab_node(self,node_name, lang, title, method, is_node, state.child_counter + state.child_child_counter,state)

def menu_auto_recipes(self,lang,menu_check,recipes_name='AUTO_RECIPES') -> None:
    """
    Main loop to process doc.auto_recipes().

    Preserves original semantics while improving readability:
    - Uses Level enum for depth comparisons.
    - Tracks all flags/counters in MenuState.
    - Logs actions consistently with the original print calls.
    """
    # Unpack auto_recipes into separate lists (nodes and methods)
    # Matches your explicit (index-based) access to doc.auto_recipes()
    recipes_nodes = self.tester.doc.auto_recipes()[0]
    recipes_methods = self.tester.doc.auto_recipes()[1]
    # Initialize state and child menu
    self.string_list = []
    self.method_list = []
    self.node_name_list = []
    state = MenuState()
    state.child_menu = child_menu_start(self)
    state.child_menu_first = state.child_menu  # constant for the whole run, do not walk the tree again for every child
    state.check_auto_recipes = menu_check
    self.list_image_state = []
    if recipes_name == 'AUTO_RECIPES':
        for index, (node, bake_method) in enumerate(zip(recipes_nodes, recipes_methods)):
            self.report_progress(index + 1, len(recipes_nodes), f"{lang} {node}")
            # Uncomment to limit iterations (as in original code)
            #if index == 30:
            #    break
            # Determine depth and node name
            depth, node_name = node_parts(node)

            # Retrieve localized title; you switched to English, so we keep language="en"
            title = get_title(self,node_name, language=lang)
            self.title_en = get_title_en(self,node_name)
            if bake_method is not None:
                method = get_method(self,bake_method, language=lang)
            else:
                method = None
            # Decide whether this path component represents a 'node' (based on name heuristic)
            is_node = is_node_name(node_name)

            # Route to the appropriate handler based on depth
            if depth == Level.MAIN:
                handle_main(self,node_name, title, method,lang, is_node, state)

            elif depth == Level.CHILD:
                handle_child(self,node_name, title,method,lang, is_node, state)

            elif depth == Level.CHILD_CHILD:
                handle_child_child(self,node_name, title,method,lang, is_node, state)

            elif depth == Level.CHILD_CHILD_CHILD:
                handle_child_child_child(self,node_name, title,method, lang, is_node, state)

            else:
                # Fallback for unexpected depths
                print(f"Unhandled depth {depth} for node {node_name}")

        # Final commit after iteration
        if recipes_nodes:
            grab_node(self,node_name, lang, title, method,False, state.child_counter + state.child_child_counter,state)
    else:
        self.tester.device.touch[85].push()  # go to program reheat programs
        self.text_name(f"Check auto recipes {recipes_name} lang = {lang} MENU = {menu_check}", report_create=5)
        string_list = []
        self.title_en =  lang
        for node_name in self.tester.doc.extra_auto_recipes()[0][recipes_name]:
            #print(f"Node: {node_name}, Title: {get_title(node_name)}")
            string_list.append(self.tester.doc.translation_table[f"AUTO_PROGRAM_{node_name}_TITLE"][lang])
        node_name_list = self.tester.doc.extra_auto_recipes()[0][recipes_name]
        method_list = None
        dict_string,method_name = sort_and_join_node_and_method_new(string_list, method_list,node_name_list, language=lang)
        #print('state',state.check_auto_recipes)
        # Print grouped nodes and perform comparison logic
        if state.check_auto_recipes == 'node':
           #print('go to node')
            compere_node_string(self,lang,dict_string,method_name)
        elif state.check_auto_recipes == 'running':
            prerunning_node_menu(self,lang,dict_string,method_name,state,state.check_auto_recipes,recipes_name)
        elif state.check_auto_recipes == 'prerunning':
            #print('checking prerunning recipes')
            prerunning_node_menu(self,lang,dict_string,method_name,state,state.check_auto_recipes,recipes_name)
        else:
            print ('Name of the state.check_auto_recipes is incorrect !!!',state.check_auto_recipes)
        