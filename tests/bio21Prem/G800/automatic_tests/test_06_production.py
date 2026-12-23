import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21Prem.G800 import dc,test_base_factory
from bio21Prem.data import SUPPORTED_MODELS
from lib.manual_program_models import filter_production_models
from bio21Prem.data import SELECT_EXECUTOR, TEMP_RANGE,DATA_ROOT
from time import sleep
from random import randint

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
from enum import Enum
OVEN_TYPE = dc.Type.G800
OVEN_BRAND = dc.Brand.DEFAULT
OVEN_MODEL = dc.Model.MF_60
UI_VERSION = "1.0.1.7.8"
PB_VERSION = "10.0.1.6.70"
FREQ_OFFSET = 50
W100 = 2000
CROP_HEAD = ['production', 'head']
CROP_TEXT = ['production', 'text']
device_G800 = True
def settings(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G800, "Settings", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb,self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def start_up_settings(self):  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        PARAMETER_PATH_G800, "Startup_settings", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb,self.tester.device.model_str))
    get_temp = tabular_sheet_to_dict(ws)
    return get_temp

def t(timer):
    print(time()-timer)

def display_color(self,frame):
    # Extract red, green, and blue channels
    b = frame[:, :, 0]  # Blue channel
    g = frame[:, :, 1]  # Green channel
    r = frame[:, :, 2]  # Red channel
    b_mean = np.mean(b)
    g_mean = np.mean(g)
    r_mean = np.mean(r)
    # Determine the dominant color
    if b_mean > g_mean and b_mean > r_mean:
       return 'blue'
    elif g_mean > r_mean and g_mean > b_mean:
        return 'green'
    else:
        return 'red'

def error_6_production(self):
    self.tester.das.main = 0
    sleep(3)
    self.tester.das.main = 1
    sleep(10)
    #-----Step 1
    self.tester.device.button[0].push()
    self.tester.device.button[1].push()
    self.tester.device.button[4].push()
    self.tester.device.button[5].push()
    #-----Step 3
    self.tester.device.encoder[0].push()
    #-----Step 4
    for i in range(1, 22):
        self.tester.device.button[i].push()
    img = self.grab_image(set_exposure=-7)
    self.compare_text(f"Error 6 detected", self.crop_image(img,['display','error']), 
       'Err 06', 'check error 6',language='EN') 

def startProduction(self):
    self.tester.das.main = 0
    sleep(3)
    self.tester.das.main = 1
    self.tester.das.digital_out[6] = 0 # door open
    sleep(10)
    #-----Step 1
    self.tester.device.button[0].push()
    self.tester.device.button[1].push()
    self.tester.device.button[4].push()
    self.tester.device.button[5].push()
    sleep(1)
    if self.tester.device.model_str in ['PY_60','PYROSA_60','CMWPY_60']:
        self.pyro_lock()
    #-----Step 2
    self.tester.das.digital_out[6] = 1 # door close
    #-----Step 3
    self.tester.device.encoder[0].push()

    #-----Step 4
    for i in range(1, 22):
        self.tester.device.button[i].push()  

    sleep(3)
    read_relay = self.tester.das.digital_in[14, 22]
    self.true_icon(f"check relay: {read_relay[0]}", read_relay[0], 'Cool fan ON')
    self.true_icon(f"check relay: {read_relay[1]}", read_relay[1], 'oven light ON')

def startProductionTextCompare(self):
    self.tester.das.main = 0
    sleep(3)
    self.tester.das.main = 1
    sleep(10)
    self.tester.das.digital_out[6] = 0 # door open
    #-----Step 1
    self.tester.device.button[0].push()
    self.tester.device.button[1].push()
    self.tester.device.button[4].push()
    self.tester.device.button[5].push()
    if self.tester.device.model_str in ['PY_60','PYROSA_60','CMWPY_60']:
        self.pyro_lock()
    img = self.grab_image(set_exposure=-7)
    production_mode = self.crop_image(img, CROP_HEAD)
    self.compare_text("Compare text: Produkcijski način", production_mode, "Produkcijski način",language='SL')

    text_from_image = self.crop_image(img, ['production', 'ui_verzija'])
    self.compare_text("Compare text:", text_from_image, UI_VERSION, )

    text_from_image = self.crop_image(img, ['production', 'pb_verzija'])
    self.compare_text("Compare text:", text_from_image, PB_VERSION, )

    text_from_image = self.crop_image(img, ['production', 'model'])
    self.compare_text("Compare text:", text_from_image, self.tester.device.model_str,)
    #-----Step 2
    self.tester.das.digital_out[6] = 1 # door close
    #-----Step 3
    self.tester.device.encoder[0].push()


    #-----Step 4
    for i in range(1, 22):
        self.tester.device.button[i].push()  

    self.compare_text_production_mode("Test tipk")        

def startup_settings(self):
    self.tester.das.main = 0
    sleep(3)
    self.tester.das.main = 1
    self.tester.das.digital_out[6] = 0 # door open
    sleep(10)
    if self.tester.device.model_str in ['PY_60','PYROSA_60','CMWPY_60']:
        self.pyro_lock()
    sleep(5)
    self.tester.das.digital_out[6] = 1 # door close
    self.text_name(f'Check startup settings menu',report_create=20)
    startup_param = start_up_settings(self)
    for menu_startup in startup_param:
        default_param =startup_param[menu_startup]['default']
        if menu_startup == 'Language':
            cropImage = ['auto_menu','body']
        elif menu_startup == 'Clock':
            cropImage = ['settings_menu','clock']
        elif menu_startup == 'Water hardness':
            cropImage = ['settings_menu','water_hardness']
        
        img = self.grab_image(set_exposure=-6)
        self.compare_text(f"Check settings startup menu {menu_startup}", self.crop_image(img,cropImage), 
                             f'{default_param}', language='EN')
        self.tester.device.encoder[0].push()

def settings_default(self):
    self.standby_mode()
    self.tester.device.button[0].push()
    self.tester.device.button[1].push()
    self.tester.device.button[6].push(encoder=device_G800)
    self.tester.device.encoder[0].push()
    self.text_name(f'Check settings menu default value',report_create=20)
    settings_param = settings(self)
    for settings_default in settings_param:
        
        default_param  = settings_param[settings_default]['default']
        if settings_default == 'Clock':
            cropImage = ['settings_menu','clock']
        elif settings_default == 'Volume':
            cropImage = ['settings_menu','volume_int']
        elif settings_default =='Touch sound':
            on_off_state = 'green' # default is on
            cropImage =  ['settings_menu','on_off_state']
        elif settings_default == 'Night mode':
            cropImage = ['display','all']
        elif settings_default == 'Display in standby':
            on_off_state = 'red' # default is off
            cropImage =  ['settings_menu','on_off_state']
        elif settings_default == 'Auto fast preheat':
            on_off_state = 'red' #default is off
            cropImage =  ['settings_menu','on_off_state']
        elif settings_default == 'Show all systems':
            on_off_state ='red' #default is off
            cropImage =  ['settings_menu','on_off_state']
        elif settings_default == 'Reset settings to factory':
            cropImage = ['display','all']
        elif settings_default == 'Water hardness':
            cropImage =  ['settings_menu','water_hardness']
        elif settings_default == 'Language':
            cropImage =  ['auto_menu','body']
        
        if default_param != 'None' and cropImage[1] != 'on_off_state':
            img = self.grab_image(set_exposure=-6)
            self.compare_text(f"Check settings default menu {settings_default}", self.crop_image(img,cropImage), f'{default_param}', language='EN')
            self.tester.device.button[3].push()
        elif cropImage[1] == 'on_off_state':
            img = self.grab_image(set_exposure=-6)
            self.compare_string(f"Check settings default menu {settings_default}",display_color(self,self.crop_image(img,cropImage)),f'{on_off_state}',default_param)
            self.tester.device.button[3].push()
        else:
            self.tester.device.button[3].push()
    self.tester.device.button[10].push()
    self.tester.device.encoder[0].push()
    for settings_default in settings_param:
        
        default_param  = settings_param[settings_default]['default']
        if settings_default == 'Volume':
            self.tester.device.button[6].push(4)
            
        elif settings_default == 'Display in standby':
            self.tester.device.button[7].push(encoder=device_G800)
        self.tester.device.button[3].push()
            
            
class Test_M1_ProductionModeMF_60(test_base_factory(dc.Model.MF_60, OVEN_BRAND)): 
    
    def test_00_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        #-----start
        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_G800()

        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        tLogger=wait(2)

        #-----Step 6
        sleep(2)
        self.compare_heaters('SubBottomTop1', system_heaters)
        tLogger=wait(3)

        #-----Step 7
        sleep(2)
        self.compare_heaters('subHotAirGrill1', system_heaters)
        tLogger=wait(3)

        #-----Step 8
        tLogger=wait(1)

        #-----Step 9
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        sleep(2)
        read_relay = self.tester.das.digital_in[23]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'Oven fan OFF')
        tLogger=wait(3)
       
        #-----Step 10
        sleep(2)
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(2)
        self.tester.das.digital_out[6] = 1 # door
        sleep(3)
        read_relay = self.tester.das.digital_in[14 ,22]
        self.true_icon(f"check relay: {read_relay[1]}", not read_relay[1], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[0]}", not read_relay[0], 'oven light OFF')
        # sleep(2)

        # #-----Step 11
        # read_relay = self.tester.das.digital_in[:]
        # self.true_icon(f"check relay: {read_relay[22]}", not read_relay[22], 'cooling fan OFF')
        # self.true_icon(f"check relay: {read_relay[14]}", not read_relay[14], 'oven light OFF')
        startup_settings(self)
        settings_default(self)
    
    def test_01_text_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        startProductionTextCompare(self)
        tLogger = 0
        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        self.compare_text_production_mode("počakaj...")
        tLogger=wait(2)

        #-----Step 6
        sleep(1)
        self.compare_text_production_mode("Test grelcev")
        tLogger=wait(6)

        #-----Step 7

        #-----Step 8

        #-----Step 9
        sleep(1)
        self.compare_text_production_mode("ODPRI VRATA")
        self.tester.das.digital_out[6] = 0 # door
        sleep(1)
        self.compare_text_production_mode("VSTAVI MESNO SONDO")
        self.tester.das.digital_out[4] = 1 # meat 

       
        #-----Step 10
        sleep(3)
        self.compare_text_production_mode("ODSTRANI MESNO SONDO")
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(3)
        self.compare_text_production_mode("ZAPRI VRATA")
        self.tester.das.digital_out[6] = 1 # door
        
        sleep(1)
        self.compare_text_production_mode("Konec")
        # sleep(2)
class Test_M2_ProductionModeMFSA_60(test_base_factory(dc.Model.MFSA_60, OVEN_BRAND)):
    
    def test_00_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        #-----start
        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_G800()

        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        tLogger=wait(2)

        #-----Step 6
        sleep(2)
        self.compare_heaters('SubBottomTop1', system_heaters)
        tLogger=wait(3)


        #-----Step 7
        sleep(2)
        self.compare_heaters('subHotAirGrill1', system_heaters)
        tLogger=wait(3)


        #-----Step 8
        tLogger=wait(1.5)
        read_relay = self.tester.das.digital_in[12]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'Steam gen ON')


        #-----Step 9
        # tLogger=wait(1)

        #-----Step 10
        self.tester.das.digital_out[5] = 0 # tank

        #-----Step 11
        sleep(1)
        self.tester.das.digital_out[5] = 1 # tank
        tLogger=wait(3)

        #-----Step 12
        tLogger=wait(1.5)

        #-----Step 13
        sleep(2)
        read_relay = self.tester.das.digital_in[15]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'pump in ON')
        tLogger=wait(3)
        sleep(2)
        read_relay = self.tester.das.digital_in[18]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'pump out ON')
        tLogger=wait(3)

        #-----Step 14
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        sleep(2)
        read_relay = self.tester.das.digital_in[23]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'Oven fan OFF')
       
        #-----Step 15
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(2)
        self.tester.das.digital_out[6] = 1 # door
        sleep(3)
        read_relay = self.tester.das.digital_in[14, 22]
        self.true_icon(f"check relay: {read_relay[1]}", not read_relay[1], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[0]}", not read_relay[0], 'oven light OFF')
        # sleep(2)

        # #-----Step 16
        # read_relay = self.tester.das.digital_in[:]
        # self.true_icon(f"check relay: {read_relay[22]}", not read_relay[22], 'cooling fan OFF')
        # self.true_icon(f"check relay: {read_relay[14]}", not read_relay[14], 'oven light OFF')
        startup_settings(self)
        settings_default(self)
    
    def test_01_text_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp
        tLogger = 0
        startProductionTextCompare(self)

        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        self.compare_text_production_mode("počakaj...")
        tLogger=wait(2)

        #-----Step 6
        sleep(1)
        self.compare_text_production_mode("Test grelcev")
        tLogger=wait(6)

        #-----Step 7

        #-----Step 8
        sleep(1)
        self.compare_text_production_mode("Test parnega generatorja")
        tLogger=wait(3)
        sleep(0.5)
        #-----Step 10
        self.compare_text_production_mode("ODSTRANI POSODO")
        self.tester.das.digital_out[5] = 0 # tank

        #-----Step 11
        sleep(2)
        self.compare_text_production_mode("VSTAVI POSODO")
        self.tester.das.digital_out[5] = 1 # tank
        #-----Step 13
        sleep(2)
        self.compare_text_production_mode("počakaj...")
        sleep(2)
        self.compare_text_production_mode("Test črpalke - IN")
        tLogger=wait(3)
        self.compare_text_production_mode("Test črpalke - OUT")
        sleep(5)
        self.compare_text_production_mode("ODPRI VRATA")
        self.tester.das.digital_out[6] = 0 # door
        sleep(1)
        self.compare_text_production_mode("VSTAVI MESNO SONDO")
        self.tester.das.digital_out[4] = 1 # meat 
        #-----Step 10
        sleep(3)
        self.compare_text_production_mode("ODSTRANI MESNO SONDO")
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(3)
        self.compare_text_production_mode("ZAPRI VRATA")
        self.tester.das.digital_out[6] = 1 # door
        
        sleep(1)
        self.compare_text_production_mode("Konec")
        # sleep(2)
class Test_M3_ProductionModePYRO_60(test_base_factory(dc.Model.PY_60, OVEN_BRAND)):
    
    def test_00_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        #-----start
        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_G800()

        #-----Step 5
        read_relay = self.tester.das.digital_in[22]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'cooling fan ON')
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        tLogger=wait(2)
        self.tester.das.digital_out[7] = 1
        #-----Step 6
        sleep(2)
        self.compare_heaters('SubBottomTop1', system_heaters)
        # self.check_all_heaters('SubBottomTop1', system_heaters, 'heaters ON') # check preheat heaters
        tLogger=wait(3)

        #-----Step 7
        sleep(2)
        self.compare_heaters('subHotAirGrill1', system_heaters)
        # self.check_all_heaters('subHotAirGrill1', system_heaters, 'heaters ON') # check preheat heaters
        tLogger=wait(3)

        #-----Step 8
        tLogger=wait(1)

        #-----Step 9
        read_relay = self.tester.das.digital_in[15]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'cooling fan 2x ON')
        self.tester.device.encoder[0].push()
        self.tester.das.digital_out[7] = 0
        sleep(1)
        read_relay = self.tester.das.digital_in[15]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'cooling fan 2x OFF')
        tLogger=wait(5)

        #-----Step 10
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        sleep(2)
        read_relay = self.tester.das.digital_in[23]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'Oven fan OFF')
       
        #-----Step 11
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(2)
        self.tester.das.digital_out[6] = 1 # door
        sleep(3)
        read_relay = self.tester.das.digital_in[14, 22]
        self.true_icon(f"check relay: {read_relay[1]}", not read_relay[1], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[0]}", not read_relay[0], 'oven light OFF')
        # sleep(2)
        startup_settings(self)
        settings_default(self)

    def test_01_text_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp
        startProductionTextCompare(self)
        tLogger = 0
        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        self.compare_text_production_mode("počakaj...")
        for rep in range(10):
            if self.tester.das.digital_in[18] == True:  
                self.tester.das.digital_out[7] = 1
                self.true_icon('Door lock',True)
                break
            elif rep > 8:
                    self.true_icon('Door lock',False)
                    break
            sleep(1)
        tLogger=wait(2)

        #-----Step 6
        sleep(1)
        self.compare_text_production_mode("Test grelcev")
        tLogger=wait(6)

        #-----Step 7

        #-----Step 8

        #-----Step 9
        sleep(1)
        self.compare_text_production_mode("Test zapore vrat")
        self.tester.device.encoder[0].push()
        for rep in range(10):
            if self.tester.das.digital_in[18] == True:  
                self.tester.das.digital_out[7] = 0
                self.true_icon('Door unlock',True)
                break
            elif rep > 8:
                self.true_icon('Door unlock',False)
                break
            sleep(1)
        self.compare_text_production_mode("ODPRI VRATA")
        self.tester.das.digital_out[6] = 0 # door
        sleep(1)
        self.compare_text_production_mode("VSTAVI MESNO SONDO")
        self.tester.das.digital_out[4] = 1 # meat 
        #-----Step 10
        sleep(3)
        self.compare_text_production_mode("ODSTRANI MESNO SONDO")
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(3)
        self.compare_text_production_mode("ZAPRI VRATA")
        self.tester.das.digital_out[6] = 1 # door
        
        sleep(1)
        self.compare_text_production_mode("Konec")
        # sleep(2)

    def test_02_pyro_error(self):
        error_6_production(self) 
class Test_M4_ProductionModePYROSA_60(test_base_factory(dc.Model.PYROSA_60, OVEN_BRAND)):
    
    def test_00_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        #-----start
        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_G800()

        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        tLogger=wait(2)
        self.tester.das.digital_out[7] = 1
        #-----Step 6
        sleep(2)
        self.compare_heaters('SubBottomTop1', system_heaters)
        tLogger=wait(3)


        #-----Step 7
        sleep(2)
        self.compare_heaters('subHotAirGrill1', system_heaters)
        tLogger=wait(3)


        #-----Step 8
        tLogger=wait(1.5)
        read_relay = self.tester.das.digital_in[13]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'Steam gen ON')

        #-----Step 9
        # tLogger=wait(1)

        #-----Step 10
        self.tester.das.digital_out[5] = 0 # tank

        #-----Step 11
        sleep(1)
        self.tester.das.digital_out[5] = 1 # tank
        tLogger=wait(3)

        #-----Step 12
        tLogger=wait(1.5)

        #-----Step 13
        sleep(2)
        read_relay = self.tester.das.digital_in[16]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'pump in ON')
        tLogger=wait(3)
        sleep(2)
        read_relay = self.tester.das.digital_in[17]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'pump out ON')
        tLogger=wait(3)
        

        #-----Step 14
        sleep(2)
        read_relay = self.tester.das.digital_in[15]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'cooling fan 2x ON')
        self.tester.device.encoder[0].push()
        self.tester.das.digital_out[7] = 1
        sleep(1)
        read_relay = self.tester.das.digital_in[15]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'cooling fan 2x OFF')
        tLogger=wait(5)

        #-----Step 15
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        sleep(2)
        read_relay = self.tester.das.digital_in[23]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'Oven fan OFF')
       
        #-----Step 16
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(2)
        self.tester.das.digital_out[6] = 1 # door
        sleep(3)
        read_relay = self.tester.das.digital_in[14, 22]
        self.true_icon(f"check relay: {read_relay[1]}", not read_relay[1], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[0]}", not read_relay[0], 'oven light OFF')
        # sleep(2)
        startup_settings(self)
        settings_default(self)
    
    def test_01_text_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp
        tLogger = 0
        startProductionTextCompare(self)

        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        self.compare_text_production_mode("počakaj...")
        for rep in range(10):
            if self.tester.das.digital_in[18] == True:  
                self.tester.das.digital_out[7] = 1
                self.true_icon('Door lock',True)
                break
            elif rep > 8:
                    self.true_icon('Door lock',False)
                    break
            sleep(1)
        tLogger=wait(2)

        #-----Step 6
        sleep(1)
        self.compare_text_production_mode("Test grelcev")
        tLogger=wait(6)
        sleep(1)
        self.compare_text_production_mode("Test parnega generatorja")
        tLogger=wait(3)
        sleep(0.5)
        #-----Step 10
        self.compare_text_production_mode("ODSTRANI POSODO")
        self.tester.das.digital_out[5] = 0 # tank

        #-----Step 11
        sleep(2)
        self.compare_text_production_mode("VSTAVI POSODO")
        self.tester.das.digital_out[5] = 1 # tank
        #-----Step 13
        sleep(2)
        self.compare_text_production_mode("počakaj...")
        sleep(2)
        self.compare_text_production_mode("Test črpalke - IN")
        tLogger=wait(3)
        self.compare_text_production_mode("Test črpalke - OUT")
        sleep(5)
        self.compare_text_production_mode("Test zapore vrat")
        self.tester.device.encoder[0].push()
        for rep in range(10):
            if self.tester.das.digital_in[18] == True:  
                self.tester.das.digital_out[7] = 0
                self.true_icon('Door unlock',True)
                break
            elif rep > 8:
                self.true_icon('Door unlock',False)
                break
            sleep(1)
        sleep(1)
        self.compare_text_production_mode("ODPRI VRATA")
        self.tester.das.digital_out[6] = 0 # door
        sleep(1)
        self.compare_text_production_mode("VSTAVI MESNO SONDO")
        self.tester.das.digital_out[4] = 1 # meat 
        #-----Step 10
        sleep(3)
        self.compare_text_production_mode("ODSTRANI MESNO SONDO")
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(3)
        self.compare_text_production_mode("ZAPRI VRATA")
        self.tester.das.digital_out[6] = 1 # door
        sleep(1)
        self.compare_text_production_mode("Konec")

    def test_02_pyro_error(self):
        error_6_production(self)
class Test_M5_ProductionModeCSTEAM_60(test_base_factory(dc.Model.CSTEAM_60, OVEN_BRAND)):
    def test_00_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        #-----start
        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_G800()

        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        tLogger=wait(2)

        #-----Step 6
        sleep(2)
        self.compare_heaters('SubBottomTop1', system_heaters)
        tLogger=wait(3)


        #-----Step 7
        sleep(2)
        self.compare_heaters('subHotAirGrill1', system_heaters)
        tLogger=wait(3)


        #-----Step 8
        tLogger=wait(1.5)
        read_relay = self.tester.das.digital_in[12]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'Steam gen ON')


        #-----Step 9
        # tLogger=wait(1)

        #-----Step 10
        self.tester.das.digital_out[5] = 0 # tank

        #-----Step 11
        sleep(1)
        self.tester.das.digital_out[5] = 1 # tank
        tLogger=wait(3)

        #-----Step 12
        tLogger=wait(1.5)

        #-----Step 13
        sleep(2)
        read_relay = self.tester.das.digital_in[15]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'pump in ON')
        tLogger=wait(3)
        sleep(2)
        read_relay = self.tester.das.digital_in[18]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'pump out ON')
        tLogger=wait(3)

        #-----Step 14
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        sleep(2)
        read_relay = self.tester.das.digital_in[23]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'Oven fan OFF')
       
        #-----Step 15
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(2)
        self.tester.das.digital_out[6] = 1 # door
        sleep(3)
        read_relay = self.tester.das.digital_in[14, 22]
        self.true_icon(f"check relay: {read_relay[1]}", not read_relay[1], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[0]}", not read_relay[0], 'oven light OFF')
        # sleep(2)
        startup_settings(self)
        settings_default(self)
    
    def test_01_text_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp
        tLogger = 0
        startProductionTextCompare(self)

        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        self.compare_text_production_mode("počakaj...")
        tLogger=wait(2)

        #-----Step 6
        sleep(1)
        self.compare_text_production_mode("Test grelcev")
        tLogger=wait(6)

        #-----Step 7

        #-----Step 8
        sleep(1)
        self.compare_text_production_mode("Test parnega generatorja")
        tLogger=wait(3)
        sleep(0.5)
        #-----Step 10
        self.compare_text_production_mode("ODSTRANI POSODO")
        self.tester.das.digital_out[5] = 0 # tank

        #-----Step 11
        sleep(2)
        self.compare_text_production_mode("VSTAVI POSODO")
        self.tester.das.digital_out[5] = 1 # tank
        #-----Step 13
        sleep(2)
        self.compare_text_production_mode("počakaj...")
        sleep(2)
        self.compare_text_production_mode("Test črpalke - IN")
        tLogger=wait(3)
        self.compare_text_production_mode("Test črpalke - OUT")
        sleep(5)
        self.compare_text_production_mode("ODPRI VRATA")
        self.tester.das.digital_out[6] = 0 # door
        sleep(1)
        self.compare_text_production_mode("VSTAVI MESNO SONDO")
        self.tester.das.digital_out[4] = 1 # meat 
        #-----Step 10
        sleep(3)
        self.compare_text_production_mode("ODSTRANI MESNO SONDO")
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(3)
        self.compare_text_production_mode("ZAPRI VRATA")
        self.tester.das.digital_out[6] = 1 # door
        
        sleep(1)
        self.compare_text_production_mode("Konec")
class Test_M6_ProductionModeCMW_60(test_base_factory(dc.Model.CMW_60, OVEN_BRAND)):
    def test_00_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp
    
        def check_true(documentation_freq):
            freq = self.tester.das.read_pwm[0]['f']
            self.true_icon(f"Req: {documentation_freq} real:", abs(freq - documentation_freq) < FREQ_OFFSET, freq)

        #-----start
        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_G800()

        #-----Step 5
        read_relay = self.tester.das.digital_in[22]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'cooling fan ON')
        self.tester.device.button[11].push()
        sleep(3)

        #-----Step 6
        for _ in range(10):
            self.tester.device.button[7].push(encoder=device_G800)
            self.tester.das.read_pwm[0]['f']
        check_true(2200)
        for _ in range(18):
            self.tester.device.button[6].push(encoder=device_G800)
            self.tester.das.read_pwm[0]['f']
        check_true(1800)
        for _ in range(8):
            self.tester.device.button[7].push(encoder=device_G800)
            self.tester.das.read_pwm[0]['f']
        check_true(2000)
        read_relay = self.tester.das.digital_in[13]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'inverter ON')

        #-----Step 7
        # 20 s freq check
        self.tester.device.encoder[0].push()
        timer2 = time()-1.2
        sleep(5)
        check_true(2000)
        sleep(5)
        check_true(2000)
        sleep(5)
        check_true(2000)
        tLogger=wait(20)

        #-----Step 8
        sleep(2)
        read_relay = self.tester.das.digital_in[19]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'Stirer ON')
        tLogger=wait(5)

        #-----Step 9
        sleep(2)
        self.compare_heaters('SubBottomTop1', system_heaters)
        tLogger=wait(3)

        #-----Step 10
        sleep(2)
        self.compare_heaters('subHotAirGrill1', system_heaters)
        tLogger=wait(3)

        #-----Step 11
        tLogger=wait(1)

        #-----Step 12
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        sleep(2)
        read_relay = self.tester.das.digital_in[23]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'Oven fan OFF')
        tLogger=wait(3)
       
        #-----Step 13
        sleep(2)
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(2)
        self.tester.das.digital_out[6] = 1 # door
        sleep(3)
        read_relay = self.tester.das.digital_in[14 ,22]
        self.true_icon(f"check relay: {read_relay[1]}", not read_relay[1], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[0]}", not read_relay[0], 'oven light OFF')
        # sleep(2)
        startup_settings(self)
        settings_default(self)
    
    def test_01_text_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        startProductionTextCompare(self)
        tLogger = 0
        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        self.compare_text_production_mode("počakaj...")
        tLogger=wait(5)
         #-----Step 6
        self.compare_text_production_mode("Frekvenca Inverterja:")
        self.tester.device.encoder[0].push()
        tLogger=wait(10)
        #-----Step 7
        self.compare_text_production_mode("MW test",cropMode=['production', 'text_small'])
        tLogger=wait(12)
        #-----Step 8
        self.compare_text_production_mode("MW stirer test",cropMode=['production', 'text_small'])
        tLogger=wait(5)
        #-----Step 9,10,11
        self.compare_text_production_mode("Test grelcev")
        tLogger=wait(6)
        #-----Step 12
        self.compare_text_production_mode("ODPRI VRATA")
        self.tester.das.digital_out[6] = 0 # door
        #-----Step 10
        sleep(3)
        self.compare_text_production_mode("ZAPRI VRATA")
        self.tester.das.digital_out[6] = 1 # door   
        sleep(2)
        self.compare_text_production_mode("Konec")
class Test_M7_ProductionModeCMWPY_60(test_base_factory(dc.Model.CMWPY_60, OVEN_BRAND)):
    def test_00_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp
    
        def check_true(documentation_freq):
            freq = self.tester.das.read_pwm[0]['f']
            self.true_icon(f"Req: {documentation_freq} real:", abs(freq - documentation_freq) < FREQ_OFFSET, freq)

        #-----start
        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_G800()

        #-----Step 5
        read_relay = self.tester.das.digital_in[22]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'cooling fan ON')
        self.tester.device.button[11].push()
        sleep(3)
        self.tester.das.digital_out[7] = 1
        #-----Step 6
        for _ in range(10):
            self.tester.device.button[7].push(encoder=device_G800)
            self.tester.das.read_pwm[0]['f']
        check_true(2200)
        for _ in range(18):
            self.tester.device.button[6].push(encoder=device_G800)
            self.tester.das.read_pwm[0]['f']
        check_true(1800)
        for _ in range(8):
            self.tester.device.button[7].push(encoder=device_G800)
            self.tester.das.read_pwm[0]['f']
        check_true(2000)
        read_relay = self.tester.das.digital_in[13]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'inverter ON')

        #-----Step 7
        # 20 s freq check
        self.tester.device.encoder[0].push()
        self.tester.das.digital_out[7] = 0
        timer2 = time()-1.2
        sleep(5)
        check_true(2000)
        sleep(5)
        check_true(2000)
        sleep(5)
        check_true(2000)
        tLogger=wait(20)

        #-----Step 8
        sleep(2)
        read_relay = self.tester.das.digital_in[19]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'Stirer ON')
        tLogger=wait(5)

        #-----Step 9
        sleep(2)
        self.compare_heaters('SubBottomTop1', system_heaters)
        tLogger=wait(3)

        #-----Step 10
        sleep(2)
        self.compare_heaters('subHotAirGrill1', system_heaters)
        tLogger=wait(3)

        #-----Step 11
        tLogger=wait(1)

        #-----Step 12
        sleep(2)
        read_relay = self.tester.das.digital_in[15]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'cooling fan 2x ON')
        self.tester.device.encoder[0].push()
        sleep(1)
        read_relay = self.tester.das.digital_in[15]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'cooling fan 2x OFF')
        tLogger=wait(5)

        #-----Step 13
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        sleep(2)
        read_relay = self.tester.das.digital_in[23]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'Oven fan OFF')
        tLogger=wait(3)
       
        #-----Step 14
        sleep(2)
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(2)
        self.tester.das.digital_out[6] = 1 # door
        sleep(3)
        read_relay = self.tester.das.digital_in[14 ,22]
        self.true_icon(f"check relay: {read_relay[1]}", not read_relay[1], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[0]}", not read_relay[0], 'oven light OFF')
        # sleep(2)
        startup_settings(self)
        settings_default(self)

    def test_01_text_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        startProductionTextCompare(self)
        tLogger = 0
        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        self.compare_text_production_mode("počakaj...")
        tLogger=wait(5)
        for rep in range(10):
            if self.tester.das.digital_in[18] == True:  
                self.tester.das.digital_out[7] = 1
                self.true_icon('Door lock',True)
                break
            elif rep > 8:
                    self.true_icon('Door lock',False)
                    break
         #-----Step 6
        self.compare_text_production_mode("Frekvenca Inverterja:")
        self.tester.device.encoder[0].push()
        tLogger=wait(10)
        #-----Step 7
        self.compare_text_production_mode("MW test",cropMode=['production', 'text_small'])
        tLogger=wait(14)
        #-----Step 8
        self.compare_text_production_mode("MW stirer test",cropMode=['production', 'text_small'])
        tLogger=wait(5)
        #-----Step 9,10,11
        self.compare_text_production_mode("Test grelcev")
        tLogger=wait(6)
        #-----Step 12
        sleep(2)
        self.compare_text_production_mode("Test zapore vrat")
        self.tester.device.encoder[0].push()
        for rep in range(10):
            if self.tester.das.digital_in[18]:  
                self.tester.das.digital_out[7] = 0
                self.true_icon('Door unlock',True)
                break
            elif rep > 8:
                self.true_icon('Door unlock',False)
                break
            sleep(1)
        sleep(1)
        self.compare_text_production_mode("ODPRI VRATA")
        self.tester.das.digital_out[6] = 0 # door
        #-----Step 10
        sleep(3)
        self.compare_text_production_mode("ZAPRI VRATA")
        self.tester.das.digital_out[6] = 1 # door   
        sleep(2)
        self.compare_text_production_mode("Konec")

    def test_02_pyro_error(self):
        #error_6_production(self)
        settings_default(self)
class Test_M8_ProductionModeCSTEAM_45(test_base_factory(dc.Model.CSTEAM_45, OVEN_BRAND)):
    def test_00_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp

        #-----start
        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_G800()

        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        tLogger=wait(2)

        #-----Step 6
        sleep(2)
        self.compare_heaters('SubBottomTop1', system_heaters)
        tLogger=wait(3)


        #-----Step 7
        sleep(2)
        self.compare_heaters('subHotAirGrill1', system_heaters)
        tLogger=wait(3)


        #-----Step 8
        tLogger=wait(1.5)
        read_relay = self.tester.das.digital_in[12]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'Steam gen ON')


        #-----Step 9
        # tLogger=wait(1)

        #-----Step 10
        self.tester.das.digital_out[5] = 0 # tank

        #-----Step 11
        sleep(1)
        self.tester.das.digital_out[5] = 1 # tank
        tLogger=wait(3)

        #-----Step 12
        tLogger=wait(1.5)

        #-----Step 13
        sleep(2)
        read_relay = self.tester.das.digital_in[15]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'pump in ON')
        tLogger=wait(3)
        sleep(2)
        read_relay = self.tester.das.digital_in[18]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'pump out ON')
        tLogger=wait(3)

        #-----Step 14
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        sleep(2)
        read_relay = self.tester.das.digital_in[23]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'Oven fan OFF')
       
        #-----Step 15
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(2)
        self.tester.das.digital_out[6] = 1 # door
        sleep(3)
        read_relay = self.tester.das.digital_in[14, 22]
        self.true_icon(f"check relay: {read_relay[1]}", not read_relay[1], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[0]}", not read_relay[0], 'oven light OFF')
        # sleep(2)
        startup_settings(self)
        settings_default(self)
    
    def test_01_text_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp
        tLogger = 0
        startProductionTextCompare(self)

        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        self.compare_text_production_mode("počakaj...")
        tLogger=wait(2)

        #-----Step 6
        sleep(1)
        self.compare_text_production_mode("Test grelcev")
        tLogger=wait(6)

        #-----Step 7

        #-----Step 8
        sleep(1)
        self.compare_text_production_mode("Test parnega generatorja")
        tLogger=wait(3)
        sleep(0.5)
        #-----Step 10
        self.compare_text_production_mode("ODSTRANI POSODO")
        self.tester.das.digital_out[5] = 0 # tank

        #-----Step 11
        sleep(2)
        self.compare_text_production_mode("VSTAVI POSODO")
        self.tester.das.digital_out[5] = 1 # tank
        #-----Step 13
        sleep(2)
        self.compare_text_production_mode("počakaj...")
        sleep(2)
        self.compare_text_production_mode("Test črpalke - IN")
        tLogger=wait(3)
        self.compare_text_production_mode("Test črpalke - OUT")
        sleep(5)
        self.compare_text_production_mode("ODPRI VRATA")
        self.tester.das.digital_out[6] = 0 # door
        sleep(1)
        self.compare_text_production_mode("VSTAVI MESNO SONDO")
        self.tester.das.digital_out[4] = 1 # meat 
        #-----Step 10
        sleep(3)
        self.compare_text_production_mode("ODSTRANI MESNO SONDO")
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(3)
        self.compare_text_production_mode("ZAPRI VRATA")
        self.tester.das.digital_out[6] = 1 # door
        sleep(1)
        self.compare_text_production_mode("Konec")
class Test_M9_ProductionModeCMW_45(test_base_factory(dc.Model.CMW_45, OVEN_BRAND)):
    def test_00_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp
    
        def check_true(documentation_freq):
            freq = self.tester.das.read_pwm[0]['f']
            self.true_icon(f"Req: {documentation_freq} real:", abs(freq - documentation_freq) < FREQ_OFFSET, freq)

        #-----start
        startProduction(self)
        tLogger = 0
        system_heaters = self.digital_box_heaters_G800()

        #-----Step 5
        read_relay = self.tester.das.digital_in[22]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'cooling fan ON')
        self.tester.device.button[11].push()
        sleep(3)

        #-----Step 6
        for _ in range(10):
            self.tester.device.button[7].push(encoder=device_G800)
            self.tester.das.read_pwm[0]['f']
        check_true(2200)
        for _ in range(18):
            self.tester.device.button[6].push(encoder=device_G800)
            self.tester.das.read_pwm[0]['f']
        check_true(1800)
        for _ in range(8):
            self.tester.device.button[7].push(encoder=device_G800)
            self.tester.das.read_pwm[0]['f']
        check_true(2000)
        read_relay = self.tester.das.digital_in[13]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'inverter ON')

        #-----Step 7
        # 20 s freq check
        self.tester.device.encoder[0].push()
        timer2 = time()-1.2
        sleep(5)
        check_true(2000)
        sleep(5)
        check_true(2000)
        sleep(5)
        check_true(2000)
        tLogger=wait(20)

        #-----Step 8
        sleep(2)
        read_relay = self.tester.das.digital_in[19]
        self.true_icon(f"check relay: {read_relay}", read_relay, 'Stirer ON')
        tLogger=wait(5)

        #-----Step 9
        sleep(2)
        self.compare_heaters('SubBottomTop1', system_heaters)
        tLogger=wait(3)

        #-----Step 10
        sleep(2)
        self.compare_heaters('subHotAirGrill1', system_heaters)
        tLogger=wait(3)

        #-----Step 11
        tLogger=wait(1)

        #-----Step 12
        self.tester.das.digital_out[6] = 0 # door
        self.tester.das.digital_out[4] = 1 # meat 
        sleep(2)
        read_relay = self.tester.das.digital_in[23]
        self.true_icon(f"check relay: {read_relay}", not read_relay, 'Oven fan OFF')
        tLogger=wait(3)
       
        #-----Step 13
        sleep(2)
        self.tester.das.digital_out[4] = 0 # meat p
        sleep(2)
        self.tester.das.digital_out[6] = 1 # door
        sleep(3)
        read_relay = self.tester.das.digital_in[14 ,22]
        self.true_icon(f"check relay: {read_relay[1]}", not read_relay[1], 'cooling fan OFF')
        self.true_icon(f"check relay: {read_relay[0]}", not read_relay[0], 'oven light OFF')
        # sleep(2)

        startup_settings(self)
        settings_default(self)
    
    def test_01_text_production(self):
        def wait(t):
            tmp = tLogger + t
            while time() - timer2 < tmp:
                ...
            return tmp
        tLogger = 0
        startProductionTextCompare(self)
        tLogger = 0
        #-----Step 5
        self.tester.device.button[11].push()
        timer2 = time()-1.2
        self.compare_text_production_mode("počakaj...")
        tLogger=wait(5)
         #-----Step 6
        self.compare_text_production_mode("Frekvenca Inverterja:")
        self.tester.device.encoder[0].push()
        tLogger=wait(10)
        #-----Step 7
        self.compare_text_production_mode("MW test",cropMode=['production', 'text_small'])
        tLogger=wait(12)
        #-----Step 8
        self.compare_text_production_mode("MW stirer test",cropMode=['production', 'text_small'])
        tLogger=wait(5)
        #-----Step 9,10,11
        self.compare_text_production_mode("Test grelcev")
        tLogger=wait(6)
        #-----Step 12
        self.compare_text_production_mode("ODPRI VRATA")
        self.tester.das.digital_out[6] = 0 # door
        #-----Step 10
        sleep(3)
        self.compare_text_production_mode("ZAPRI VRATA")
        self.tester.das.digital_out[6] = 1 # door   
        sleep(2)
        self.compare_text_production_mode("Konec")

filter_production_models(globals(), SUPPORTED_MODELS, {
    "Test_M1_ProductionModeMF_60": "MF_60",
    "Test_M2_ProductionModeMFSA_60": "MFSA_60",
    "Test_M3_ProductionModePYRO_60": "PY_60",
    "Test_M4_ProductionModePYROSA_60": "PYROSA_60",
    "Test_M5_ProductionModeCSTEAM_60": "CSTEAM_60",
    "Test_M6_ProductionModeCMW_60": "CMW_60",
    "Test_M7_ProductionModeCMWPY_60": "CMWPY_60",
    "Test_M8_ProductionModeCSTEAM_45": "CSTEAM_45",
    "Test_M9_ProductionModeCMW_45": "CMW_45",
})
