import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21Prem.G800 import dc,test_base_factory
from bio21Prem.data import SUPPORTED_MODELS
from bio21Prem.data import SELECT_EXECUTOR, TEMP_RANGE,DATA_ROOT
from time import sleep
from random import randint
import re
from time import time
import numpy as np
from types import MethodType
from tester.helpers.unittest_addons import (
    TestCase,
    create_test_case,
    get_module,
    get_parametrized_methods_array,
    register_module_class,
)
from tester._device._bio21_prem._device import _Bio21PremBase
from typing import Callable, cast
from tester._doc._bio21Prem import Bio21Prem
from bio21Prem.G800 import DIGITAL_BOX_PATH,PARAMETER_PATH_G800
OVEN_TYPE = dc.Type.G800
OVEN_BRAND = dc.Brand.DEFAULT
OVEN_MODEL = dc.Model.MF_60
device_G800 = True
AllLevels = ['normal','minus','plus']
doc = Bio21Prem(OVEN_TYPE,OVEN_MODEL,OVEN_BRAND)
doc.configure(DATA_ROOT)
power_meddle = ['180','360','600','750']
W100 = 2000 # for MW freq check
CORECT_MESURES = 8
FREQ_OFFSET = 150

def digital_box_heaters_G800(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, 'G800'))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters

def program_proBake(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G800, "Pro_menu", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb,self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def program_extraBake(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G800, "Extras", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb,self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def program_cleaning(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G800, "cleaning", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb,self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def program_steam(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G800, "steam", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb,self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def program_microwave(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G800, "Microwave", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb,self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp
            
class MainMenu():
    model :str
    
    def info_screen(self):
        #--------The door is open----------------------------------
        self.standby_mode()
        self.tester.device.button[0].push()
        if 'PIZZA' in self.tester.doc.model.name:
            self.tester.device.encoder[0].rotate(1)
        self.tester.das.digital_out[6] = 0 #
        self.t.device.encoder[0].push(1)
        sleep(1)
        self.t.device.button[11].push()

        nodeName = "infoDoorOpen"
        cropMode = ['info_screen','center_full_cloude']
        message  = "Read The door is open. message "
        self.text_name(f'Door is open language check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode)  # ['ES', 'LT'] ne dela
        self.tester.das.digital_out[6] = 1 # door
        self.t.device.encoder[0].push(1)
        sleep(1)
        self.t.device.button[11].push()
        sleep(2)
        self.tester.device.button[0].push()

        #--------Insert the dish-------------------------------
        self.tester.device.button[0].push()
        if 'PIZZA' in self.tester.doc.model.name:
            self.tester.device.encoder[0].rotate(1)
        self.tester.device.button[6].push()
        sleep(1)
        self.t.device.encoder[0].push(1)
        sleep(1)
        self.t.device.button[11].push()
        for temp in range(40,260,10):
            self.set_temp_PT1000(temp)
            sleep(1) 
        sleep(60*4)

        nodeName = "infoInsert"
        cropMode = ['info_screen','center_full_cloude']
        message  = "Read Insert the dish. message "
        self.text_name(f'Insert the dish language check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode) 
        self.tester.device.button[0].push()
        self.set_temp_PT1000(40)

        #--------Insert the water tank reservoir. / Water reservoir is empty. Refill to resume.---
        if self.model in ['CSTEAM_60', 'CSTEAM_45']:
            self.standby_mode()
            self.tester.das.digital_out[5] = 1 # tank read
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
            self.tester.das.set_pwm2 = (200,50)
            self.tester.das.set_pwm1 = (200,50)
            self.tester.device.button[0].push()
            self.tester.device.button[1].push()
            self.tester.device.button[7].push(encoder=device_G800)
            self.tester.device.encoder[0].push()
            sleep(1)
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()
            sleep(2)
            self.tester.das.digital_out[5] = 0 # tank read
            sleep(7)

            nodeName = "infoSteamTank"
            cropMode = ['info_screen','insert_water']
            message  = "tank message "
            self.text_name(f'Insert the water tank reservoir. language check {nodeName}',report_create=30)
            for i, lang in enumerate(self.tester.doc.languages):
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
                img = self.grab_image(set_exposure=-7)
                translation = self.delete_space_infornt_next_line(self.tester.doc.translation_table[nodeName][lang])
                self.compare_text(f"Read {message} {nodeName}", self.crop_image(img,cropMode), 
                                translation, nodeName_EN, lang, language=lang)
                

            self.tester.das.digital_out[5] = 1 # tank read
            self.tester.das.set_pwm2 = (0,50)
            self.tester.das.set_pwm1 = (0,50)
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
            sleep(40)

            nodeName = "infoSteamWater1"
            cropMode = ['display','all']
            message  = "Read Water reservoir message "
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            self.text_name(f'Water reservoir is empty. Refill to resume. language check {nodeName}',report_create=30)
            for i, lang in enumerate(self.tester.doc.languages):
                self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
                img = self.grab_image(set_exposure=-7)
                translation = self.delete_space_infornt_next_line(self.tester.doc.translation_table[nodeName][lang])
                self.compare_text(f"{message} {nodeName}", self.crop_image(img,cropMode), 
                                translation, nodeName_EN, lang, language=lang)
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

            self.tester.device.button[0].push()
            
        #--------Display is locked. To unlock press +.---------
        self.tester.device.button[9].push()
        self.tester.device.button[4].push()
        self.tester.device.encoder[0].rotate(-1)
        self.tester.device.encoder[0].push()
        self.tester.device.button[0].push()
        #screen is locked
        nodeName = "infoPlusLock"
        cropMode = ['display','all']
        message  = "screen lock message "
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        self.text_name(f'Display is locked. To unlock press +. language check {nodeName}',report_create=30)
        for i, lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang))
            self.tester.device.button[0].push()
            self.t.device.encoder[0].push(1)
            sleep(1)
            self.tester.device.button[11].push()
            img = self.grab_image(set_exposure=-7)
            translation = self.delete_space_infornt_next_line(self.tester.doc.translation_table[nodeName][lang])
            self.compare_text(f"{message} {nodeName}", self.crop_image(img,cropMode), 
                            translation, nodeName_EN, lang, language=lang)
            self.tester.device.button[0].push()
        
        self.tester.device.button[0].push()
        self.tester.device.button[4].push()

        nodeName = "strDisplayLock"
        nodeName2 = "strUnlock"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Display unlock language check {nodeName} + {nodeName2}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            img = self.grab_image(set_exposure=-6)
            self.compare_text(f"Display unlock message {nodeName}", self.crop_image(img,['display','display_unlock_head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Unlock message {nodeName2}", self.crop_image(img,['display','display_unlock_text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

        self.tester.device.button[4].push()
        self.tester.device.encoder[0].push()
        sleep(0.2)
        self.tester.device.button[4].push()
        self.tester.device.button[0].push()
        
    def plus_menu(self):
        self.standby_mode()
        self.tester.device.button[0].push()
        if 'PIZZA' in self.tester.doc.model.name:
            self.tester.device.encoder[0].rotate(1)
        self.tester.device.button[4].push()

        # ------------------------- Information

        nodeName = "strInfo"
        nodeName2 = "infoBottomTop"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Plus menu - Information language check: {nodeName} + {nodeName2}',report_create=30)
        for i, lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"Information head message {nodeName}", self.crop_image(img,['display','head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Information text message {nodeName2}", self.crop_image(img,['display','long_text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        
        # ------------------------- Favorits
        
        nodeName = "strAddToFavorite"
        nodeName2 = "infoPlusFavourite"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Plus menu - favorites language check: {nodeName} + {nodeName2}',report_create=30)
        for i, lang in enumerate(self.tester.doc.languages):
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            self.tester.device.encoder[0].rotate(1)
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"Favorites head message {nodeName}", self.crop_image(img,['display','head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Favorites text message {nodeName2}", self.crop_image(img,['display','long_text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

        #---------------------------------------Display lock

        nodeName = "strDisplayLock"
        nodeName2 = "strLock"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Display lock language check {nodeName} + {nodeName2}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            self.tester.device.encoder[0].rotate(2)
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"Display lock message {nodeName}", self.crop_image(img,['display','head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Lock message {nodeName2}", self.crop_image(img,['display','text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

        # ------------------------------------------Add step

        self.tester.device.button[8].push()
        self.tester.device.encoder[0].rotate(20)
        self.tester.device.encoder[0].push()

        nodeName = "strStepBake"
        nodeName2 = "strstepBakeAdd"
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
        nodeName_EN2=self.tester.doc.translation_table[nodeName2]['EN']
        self.text_name(f'Stop bake language check {nodeName} + {nodeName2}',report_create=30)
        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[4].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"Step bake message {nodeName}", self.crop_image(img,['display','head']), 
                                self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.compare_text(f"Bake add message {nodeName2}", self.crop_image(img,['display','text']), 
                                self.tester.doc.translation_table[nodeName2][lang], nodeName_EN2, lang, language=lang)
            self.tester.device.button[10].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

        self.tester.device.button[0].push()

    def step_bake(self):
        self.standby_mode()
       
        self.tester.device.button[0].push()
        if 'PIZZA' in self.tester.doc.model.name:
            self.tester.device.encoder[0].rotate(1)
        self.tester.device.button[8].push()
        self.tester.device.encoder[0].rotate(5)
        self.tester.device.encoder[0].push()
        self.tester.device.button[4].push()
        #---------------- Add step ------------

        nodeName = "strstepBakeAdd"
        cropMode = ['display','text']
        message  = "message "
        self.text_name(f'check {nodeName}',report_create=30)
        self.check_all_languages_step(message, nodeName, cropMode) 

        #---------------- Delete step ------------

        self.tester.device.encoder[0].push(4)
        self.tester.device.button[14].push()

        nodeName = "strStepDelete"
        cropMode = ['display','text_deleted']
        message  = "message "
        self.text_name(f'check {nodeName}',report_create=30)
        self.check_all_languages_step(message, nodeName, cropMode) 

        self.tester.device.button[0].push()
              
    def add_to_favorites(self):
        self.tester.das.set_pwm2 = (200,50)
        self.standby_mode()
        self.tester.device.button[0].push()
        if 'PIZZA' in self.tester.doc.model.name:
            self.tester.device.encoder[0].rotate(1)
        system_heaters = digital_box_heaters_G800(self)
        numOfTest = 3
        temp     = []
        time     = []
        node =  []
        for  index,nodeSystem in enumerate(self.tester.doc.menu_tree['strMainManual',0].children):
    
            self.tester.device.button[8].push()
            self.tester.device.encoder[0].rotate(randint(3,10))
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(-1)
            self.rotate_left(randint(3,10))
            self.tester.device.encoder[0].rotate(-1)
            self.tester.device.button[4].push()
            self.tester.device.encoder[0].rotate(2)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(index)
            self.tester.device.encoder[0].push(15)
            self.tester.device.button[4].push()
            im = self.grab_image(set_exposure=-7)
            temp.insert(0,self.get_text(self.crop_image(im,['manual_menu','temp'])))
            time.insert(0,self.get_text(self.crop_image(im,['manual_menu','time'])))
            node.insert(0,nodeSystem.name)
            self.rotate_right(1)
            self.tester.device.encoder[0].rotate(-1)
            if index == numOfTest-1:
                break

        for i in range(numOfTest):
            self.text_name(f'Favorite system: {node[i]}',report_create=30)
            self.tester.device.button[1].push()
            self.tester.device.encoder[0].rotate(-4)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(i)
            self.tester.device.encoder[0].push()
            im = self.grab_image(set_exposure=-7)
            system = self.get_text(self.crop_image(im,["manual_menu", "system2"]))
            systemTranslation=self.tester.doc.translation_table[node[i]]['EN']
            match = re.search(r'{}'.format(re.escape(systemTranslation)), system)
            if match:
                filtered = match.group(0)  # Extract the matched word
                self.compare_string(f"Read system {node[i]}",filtered, systemTranslation)
            else:
                self.compare_text(f"Read system matched word not found {node[i]}", self.crop_image(im,["manual_menu", "system2"]), systemTranslation)
            self.compare_text(f"Read temp{node[i]}", self.crop_image(im,["manual_menu", "temp"]), temp[i])
            self.compare_text(f"Read time{node[i]}", self.crop_image(im,["manual_menu", "time"]), time[i])
            self.t.device.encoder[0].push(1)
            sleep(1)
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()
            sleep(7)
            self.check_all_heaters(node[i].replace("str", ""), system_heaters, node[i].replace('str','')) # check preheat heaters
            sleep(1)
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()

        self.tester.device.button[0].push()

        self.find_menu("strMainMyMode",device_G800=True)
        for _ in range(numOfTest):
            self.tester.device.button[14].push()
            self.tester.device.encoder[0].push()
        
        self.tester.device.button[0].push()
        self.tester.das.set_pwm2 = (0,50)

    def child_lock(self):
        self.standby_mode()
        def check_display(button):
            self.tester.device.button[button].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"button: {button}; message ", self.crop_image(img, cropMode), nodeName)
            sleep(3)
        # - translation display is unlock
        # - lock in different state and check if button is deactivated(only T0 and T4 is activated when display is locked)
        # - try all buttons in different modes (running, ...)

        system_heaters = digital_box_heaters_G800(self)
        nodeName = self.tester.doc.translation_table["infoPlusLock" ]['EN']
        cropMode = ['display','display_locked']

        #-------------running----------

        self.text_name('Manual menu - display lock check ',report_create=30)
        self.tester.device.button[0].push()
        if 'PIZZA' in self.tester.doc.model.name:
            self.tester.device.encoder[0].rotate(1) 
        self.t.device.encoder[0].push(1)
        sleep(1)
        self.tester.device.button[11].push()
        self.tester.device.button[4].push()   
        self.tester.device.encoder[0].rotate(-1)
        self.tester.device.encoder[0].push()
        check_display(17)
        check_display(8)
        check_display(1)

        self.check_all_heaters("SubBottomTop1", system_heaters, "SubBottomTop1") # check preheat heaters
        self.tester.device.button[0].push()
        sleep(7)
        read_relay = self.tester.das.digital_in
        correct_relay = [False] * 32
        self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')
        self.tester.device.button[0].push()
        if 'PIZZA' in self.tester.doc.model.name:
            self.tester.device.encoder[0].rotate(1)
        self.tester.device.button[8].push()
        self.tester.device.button[4].push()

        #-------------auto menu----------

        self.text_name('Auto menu - display lock check ',report_create=30)
        self.tester.device.button[0].push()
        self.find_menu("strMainAuto",device_G800=True)
        self.tester.device.encoder[0].push()
        self.lock_display(device_G800=True)

        check_display(16)
        check_display(8)
        check_display(1)

        self.lock_display(False)

        #-------------extra menu----------
        
        self.text_name('Extra menu - display lock check ',report_create=30)
        self.tester.device.button[0].push()
        self.find_menu("strMainExtra",device_G800=True)
        self.tester.device.encoder[0].push()
        self.lock_display(device_G800=True)
        check_display(17)
        check_display(3)
        check_display(1)

        self.lock_display(False,device_G800=True)

        #-------------cleaning----------

        self.text_name('Cleaning menu - display lock check ',report_create=30)
        self.tester.device.button[0].push()
        self.find_menu("strMainCleaning",device_G800=True)
        self.tester.device.encoder[0].push()
        self.lock_display(device_G800=True)

        check_display(17)
        check_display(8)
        check_display(1)

        self.lock_display(False,device_G800=True)

        self.tester.device.button[0].push()
        
    def MW_check_frequency(self):
        self.standby_mode()
        def mw_ON(watt, start_freq):
            start_freq = W100 * start_freq / 100
            self.tester.device.button[0].push()
            self.rotate_right(9)
            self.tester.device.encoder[0].rotate(1)
            press = 0
            if watt == 1000:
                self.rotate_right(1)
                press = 6 * 5
            elif watt == 750:
                press = 6 * 12 
            elif watt == 600:
                self.rotate_left(1)
                press = 6 * 2
            elif watt == 360:
                self.rotate_left(2)
                press = 6 * 2
            elif watt == 180:
                self.rotate_left(3)
                press = 6 * 2
            elif watt == 90:
                self.rotate_left(4)
                press = 6 * 2
            else:
                self.text_name('Wrong input of freq in mw_ON()',report_create=30)
            self.tester.device.encoder[0].rotate(1)
            self.rotate_right(press)
            sleep(1)
            self.tester.device.button[11].push()

            t0 = time()
            sleep(1)
            while time()-t0 < 10:
                self.tester.das.read_pwm[0]['f']
                if self.tester.das.read_pwm[0]['f'] > start_freq:
                    break

        def check_true(documentation_freq, iterations=10, sleep_time=0):
            correct_mesure = 0
            for _ in range(iterations):
                freq = self.tester.das.read_pwm[0]['f']
                if abs(freq - documentation_freq) < FREQ_OFFSET:
                    correct_mesure+=1
                sleep(sleep_time)
            self.true_icon(f"{time()-t1:.2f} Req: {documentation_freq} real:", correct_mesure > CORECT_MESURES, freq)
            
        def check_freq(mesure_time, documentation_freq, t1):
            documentation_freq = W100 * documentation_freq // 100
            sleep_time = mesure_time / 2
            check_true(documentation_freq)
            sleep(sleep_time)
            check_true(documentation_freq)
            self.check_all_heaters('SubMicrowave1', system_heaters, 'heaters ON') # check preheat heaters
            t0 = time()
            while time()-t0 < sleep_time + 30:
                self.tester.das.read_pwm[0]['f']
                fr = self.tester.das.read_pwm[0]['f']
                if abs(self.tester.das.read_pwm[0]['f'] - documentation_freq) > FREQ_OFFSET and abs(self.tester.das.read_pwm[0]['f'] - documentation_freq) > FREQ_OFFSET and abs(fr - documentation_freq) > FREQ_OFFSET:
                    break
            
        # -check frequency for different power set
        system_heaters = digital_box_heaters_G800(self)
        correct_relay = [False] * 32
        correct_relay[22] = True


        if self.model in ['CMW_45', 'CMWPY_45', 'CMW_60', 'CMWPY_60']:

            mw_ON(1000, 100)
            self.text_name('1000 W; 1 min, 2 min, 1 min, ... ',report_create=30)
            t1 = time()
            check_freq(60, 100, t1)
            check_freq(120, 90, t1)
            check_freq(60, 80, t1)
            check_freq(20, 60, t1)
            self.tester.device.button[0].push()
            sleep(7)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(750, 75)
            self.text_name('750 W; 5 min, 5 min, ...',report_create=30)
            t1 = time()
            check_freq(5*60, 75, t1)
            check_freq(5*60, 65, t1)
            check_freq(30, 60, t1)
            self.tester.device.button[0].push()
            sleep(7)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(600, 60)
            self.text_name('600 W; const',report_create=30)
            t1 = time()
            check_freq(60, 60, t1)
            self.tester.device.button[0].push()
            sleep(7)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(360, 60)
            self.text_name("360 W; 41/19",report_create=30)
            t1 = time()
            check_freq(41, 60, t1)
            check_freq(19, 0, t1)
            self.tester.device.button[0].push()
            sleep(7)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(180, 60)
            self.text_name("180 W; 23/37",report_create=30)
            t1 = time()
            check_freq(23, 60, t1)
            check_freq(37, 0, t1)
            self.tester.device.button[0].push()
            sleep(7)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            mw_ON(90, 60)
            self.text_name("90 W; 14/46",report_create=30)
            t1 = time()
            check_freq(14, 60, t1)
            check_freq(46, 0, t1)
            self.tester.device.button[0].push()
            t = time()
            sleep(7)
            read_relay = self.tester.das.digital_in
            self.compare_list_icon('test relay OFF',read_relay[6:23],correct_relay[6:23],'STANDBY')

            while read_relay[22]:
                sleep(1)
            print("Fan cool truned OFF after: ", time()-t)

        else: 
            self.text_name('NOT A MW MODULE',report_create=30)
    
    def favorites(self):
        """ -The door is open.
        -Insert the dish.
        -Insert the water tank reservoir.
        -Water reservoir is empty. Refill to resume.
        -Display is locked. To unlock press +.
        """
        self.standby_mode()
        self.tester.device.button[0].push()
        counter = 0
        for i in range(12): #number ob save program
            self.tester.device.button[4].push()
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(counter)
            for i in range(15):
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(1)
                counter+=1
                if counter == 67: #number of all chars
                    counter=0
            self.tester.device.button[4].push() 
        self.tester.device.button[4].push()
        self.tester.device.encoder[0].rotate(1)
        nodeName = "infoAddFavoriteFull"
        cropMode = ['display','long_text']
        message  = "message "
        nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']

        for lang in self.tester.doc.languages:
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.encoder[0].push()
            img = self.grab_image(set_exposure=-7)
            self.compare_text(f"{message} {nodeName}", self.crop_image(img,cropMode), 
                            self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.tester.device.encoder[0].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))      
        self.tester.device.button[10].push()
        
        #-----------------Delete

        self.tester.device.button[1].push()
        self.tester.device.encoder[0].rotate(-4)
        self.tester.device.encoder[0].push()
        self.tester.device.button[14].push()
        nodeName = "infoAddFavoriteDelete"
        cropMode = ['display','text']
        message  = "message "
        self.text_name(f'check {nodeName}',report_create=30)
        self.check_all_languages(message, nodeName, cropMode) 
        self.tester.device.encoder[0].push()

        for _ in range(11): #fist one is deleted before
            self.tester.device.button[14].push()
            self.tester.device.encoder[0].push() 
        
        self.tester.device.button[0].push()
    
    def gratin_and_crispy(self):
        """- after 10min in running mode check if gratin can be set
            -after 10min in finish mode check if gratin or crispy can be set
        """
        self.text_name('!!! Test not implemented !!!',report_create=20)
    
    def demo_mode(self):
        """"
        -check demo mode text translation
        -check if all heaters is off in different running system
        """
        self.standby_mode()
        self.set_up_demo_mode()
        self.tester.das.set_pwm2 = (200,50)
        self.tester.das.set_pwm1 = (200,50)
        self.text_name('Demo mode ON ',report_create=30)
        system_heaters = digital_box_heaters_G800(self)

        nodeName = "infoDemo"
        cropMode = ['info_screen','center']
        self.text_name('Language demo mode',report_create=30)
        for index, lang in enumerate(self.tester.doc.languages):
            #if index == 3: break
            self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
            self.tester.device.button[0].push()
            if 'PIZZA' in self.tester.doc.model.name:
                    self.tester.device.encoder[0].rotate(1)
            self.t.device.encoder[0].push(1)
            sleep(1)
            self.tester.device.button[11].push() 
            img = self.grab_image(set_exposure=-7)
            #self.saveImage(img,'demo') že maš
            nodeName_EN =self.tester.doc.translation_table[nodeName]['EN']
            self.compare_text(f"Read finish menu running {nodeName}", self.crop_image(img,cropMode), 
                              self.tester.doc.translation_table[nodeName][lang], nodeName_EN, lang, language=lang)
            self.tester.device.button[0].push()
            sleep(1)
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))

        #-------strMainManual---------
        self.text_name('Manual menu pre running',report_create=30)
        nodeAll = self.tester.doc.menu_tree['strMainManual',0].children
        self.standby_mode()
        for i in range(5):
            #r = randint(0, len(nodeAll)-2) # does not include Auto mode
            node = nodeAll[i]
            self.tester.device.button[0].push()
            self.rotate_right(i)
            self.t.device.encoder[0].push(1)
            sleep(1)
            self.tester.device.button[11].push()
            sleep(10)
            self.check_all_heaters('demoMode', system_heaters, node.name) # check preheat heaters
            self.tester.device.button[0].push()
            sleep(1)
        #-------strMainAuto---------
        self.standby_mode()
        self.text_name('Auto menu pre running',report_create=30)
        nodeAll = self.tester.doc.menu_tree['strMainAuto',1]
        for i in range(5):
            #r = randint(0, 10)
            node = nodeAll[i][0][0].data.tts["text"]['EN']
            self.walk_auto_menu(i,0,0,device_G800=True)
            sleep(1)
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()
            sleep(10)
            self.check_all_heaters('demoMode', system_heaters, node) # check preheat heaters
            self.tester.device.button[0].push()
            sleep(1)
        #-------strMainExtra---------
        self.text_name('Extra menu pre running',report_create=30)
        self.standby_mode()
        nodeAll = self.tester.doc.menu_tree['strMainExtra',0].children
        for i in range(len(nodeAll)-2):
            #r = randint(0, len(nodeAll)-2) #does not include Sabbath mode
            node = nodeAll[i]
            self.tester.device.button[0].push()
            self.tester.walker.current = self.tester.doc.menu_tree
            self.tester.walker.walk(node)
            self.tester.device.encoder[0].push()
            sleep(1)
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()
            sleep(10)
            self.check_all_heaters('demoMode', system_heaters, node.name) # check preheat heaters
            self.tester.device.button[0].push()
            sleep(1)
        #-------strMainCleaning---------
        self.standby_mode()
        self.text_name('Cleaning menu pre running',report_create=30)
        nodeAll = self.tester.doc.menu_tree['strMainCleaning',0].children
        node = nodeAll[0]
        self.tester.walker.current = self.tester.doc.menu_tree
        self.tester.walker.walk(node)
        self.tester.device.encoder[0].push()
        self.tester.device.button[11].push()
        sleep(1)
        self.tester.device.encoder[0].push() #if it has to comfm to start
        sleep(10)
        self.check_all_heaters('demoMode', system_heaters, node.name) # check preheat heaters
        self.tester.device.button[0].push()
        sleep(1)
        #-------demoOFF---------
        self.set_up_demo_mode()
        self.tester.das.set_pwm2 = (0,50)
        self.tester.das.set_pwm1 = (0,50)
        self.text_name('Demo mode OFF ',report_create=30)
        self.tester.device.button[0].push()
        self.tester.device.encoder[0].push(1)
        sleep(1)
        self.tester.device.button[11].push()
        self.tester.device.encoder[0].push() #if it has to comfm to start
        sleep(10)
        self.check_all_heaters('SubBottomTop1', system_heaters, node.name) # check preheat heaters
        self.tester.device.button[0].push()
        sleep(1)
    
    def aging_mode(self):
        """
        - entering T0 -> T8 -> T1 -> T4
        - test enter procedure
        """
        self.text_name('!!! Test not implemented !!!',report_create=20)
    
    def descaling(self):
        """- is possible in these model -->[MFSA_60], [PYROSA_60], [CSTEAM_60], [CSTEAM_45], [3IN1_45]
        """
        self.text_name('!!! Test not implemented !!!',report_create=20)
    
def method_generator(function_name: str) -> MethodType:
    def auto_test(obj: MainMenu) -> None:
        if function_name == 'info_screen':
            obj.info_screen()
        elif function_name == 'plus_menu':
            obj.plus_menu()
        elif function_name == 'step_bake':
            obj.step_bake()
        elif function_name == 'add_to_favorites':
            obj.add_to_favorites()
        elif function_name == 'child_lock':
            obj.child_lock()
        elif function_name =='MW_check_frequency':
            obj.MW_check_frequency()
        elif function_name == 'favorites':
            obj.favorites()
        elif function_name == 'gratin_and_crispy':
            obj.gratin_and_crispy()
        elif function_name == 'demo_mode':
            obj.demo_mode()
        elif function_name =='aging_mode':
            obj.aging_mode()
        elif function_name == 'descaling':
            obj.descaling()
    return cast(MethodType, auto_test)

def set_up_test_classes(all_models,function_name,class_name):
    module = get_module(__name__)
   
    for index,models in enumerate(all_models):
        if models not in SUPPORTED_MODELS:
            continue
        attributes = {
            "model": models,
            **get_parametrized_methods_array(
                method_generator, function_name, [[s.strip()] for s in function_name]
            ),
        }
        if index >= 10:
            index = f'_{index}'
        test_case = create_test_case(
            f'M{index}_{models}',
            attributes,
            (
                class_name,
                test_base_factory(eval(f"dc.Model.{models}"), dc.Brand.DEFAULT),
            ),
        )
        register_module_class(test_case, module)
        #print(dir(test_case))


set_up_test_classes([model.name for model in _Bio21PremBase.Model],['info_screen','plus_menu','step_bake','add_to_favorites','child_lock','MW_check_frequency',
                                                                    'favorites','gratin_and_crispy','demo_mode','aging_mode',
                                                                    'descaling'],MainMenu)


