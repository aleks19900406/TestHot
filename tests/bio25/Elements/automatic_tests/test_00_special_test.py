import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio25.Elements import dc,test_base_factory
from bio25.data import SELECT_EXECUTOR, TEMP_RANGE
from time import sleep,time
from random import randint
from bio25 import DIGITAL_BOX_PATH
from tester.helpers.reader import Engine

from tester.helpers.reader.engine import TesseractReader
import random
def image_to_text(image_arr,lang ='EN'):
    reader = TesseractReader(preprocessing=True)
    text_proc = reader.get_text(image_arr,lang)
    return text_proc

SET_BRAND = dc.Brand.DEFAULT
SET_MODEL = dc.ModelE.P_MF_SS_MW_PY_ALL_60
POWER_LIMIT = 3800
POWER_OFF = 0
def check_power_heaters_running_change_system(self,comboSystem,program,menu_find='HOME_COMBI2'):
    # in running menu change system and check power
    self.standby_mode()
    self.find_menu(menu_find)
    if comboSystem:
        self.tester.device.touch[55].push(4) # mw power max
    #start the program
    self.tester.device.button[1].push()
    self.tester.das.digital_out[self.switch('DOOR')] = 1 # close door
    POWER_60 = ['1300','1100','2100','2100','1200']
    self.set_temp_PT1000(15)
    self.text_name(f"Check power change system running {program}", report_create=40)
    for system_index,system_program in enumerate(self.tester.doc.system_programs(program)):
        sleep(10)
        # check if all heaters on and power limit
        HEATERS =self.tester.das.digital_in[3,4,5,6,8]
        total_power = sum(int(power) for power, heater in zip(POWER_60, HEATERS) if heater)
        if total_power > POWER_LIMIT:
            self.compare_string(
            text_name=f"Check power {program} {system_program}",
            icon_read=total_power,
            documentation_read=f' > {POWER_LIMIT} W',
            report_create=10,
            )
            self.compare_list_icon(
                    text_name=f'Check all heater on [3,4,5,6,8]{program} {system_program}',
                    icon_read=HEATERS,
                    documentation_read=[0,0,0,0,0],
                    program_name=None,
                    report_create=0,
                )
        else:
            self.true_icon(
            text_name=f"Check power {system_program} system={system_index}",icon_read=True,
            documentation_read=f' <{POWER_LIMIT}W')
        self.set_temp_PT1000(25+system_index*5) # increase temp
        self.tester.device.touch[104].push() # center
        if comboSystem:
            self.tester.device.touch[106].push() # system running down combo
        else:
            self.tester.device.touch[105].push() # system running down normal
        self.tester.device.touch[107].push() # ok
    
        
    # SYSTEM STOPPED
    self.tester.device.touch[30].push() # stop
    sleep(1)
    self.tester.device.touch[90].push() # stop program
    sleep(3)
    self.tester.device.touch[92].push()  # remove steam cancel
    sleep(2)
    self.tester.device.touch[92].push()  # remove steam cancel
    sleep(2)
    self.tester.device.touch[29].push() # home
    self.steam_reduction()
    self.tester.das.digital_out[self.switch('DOOR')] = 0
    sleep(30)
    self.set_temp_PT1000(15) # set temp to 20
    self.tester.das.digital_out[self.switch('DOOR')] = 1
    # run program again
    self.standby_mode()
    self.find_menu(menu_find)
    self.tester.device.touch[51].push(system_index+1)  # system down
    if comboSystem:
        self.tester.device.touch[55].push(4) # mw power max

def check_power_heaters_rand_open_door(self,comboSystem,program,menu_find='HOME_COMBI2'):
    # go to running menu
    # in running menu open door random time and check power
    self.standby_mode()
    self.find_menu(menu_find)
    if comboSystem:
        self.tester.device.touch[55].push(4) # mw power max
    
    POWER_60 = ['1300','1100','2100','2100','1200']
    self.set_temp_PT1000(15)
    
    for system_index,system_program in enumerate(self.tester.doc.system_programs(program)):
        #if system_index ==1:
        #   break
        self.text_name(f"Check power random open door {system_program}", report_create=40)
        #start the program
        self.tester.device.button[1].push()
        # door open rand time
        for repeat in range(5):
            time_open_door = random.randint(5,20) # random sleep between 5 to 20s
            time_close_door = random.randint(1,40) # random sleep between 1 to 40s
            sleep(time_open_door) 
            self.tester.das.digital_out[self.switch('DOOR')] = 0 # open door
            sleep(time_close_door)
            # check if all heaters off
            HEATERS =self.tester.das.digital_in[3,4,5,6,8]
            total_power = sum(int(power) for power, heater in zip(POWER_60, HEATERS) if heater)
            if total_power > POWER_OFF:
                self.compare_string(
                text_name=f"Check power door open {system_program}",
                icon_read=total_power,
                documentation_read=f' > {POWER_OFF} W',
                report_create=10,
                )
                self.compare_list_icon(
                        text_name=f'Check all heater off [3,4,5,6,8] {system_program} repeat={repeat} time_open={time_open_door}s time_close={time_close_door}s',
                        icon_read=HEATERS,
                        documentation_read=[0,0,0,0,0],
                        program_name=None,
                        report_create=0,
                    )
            else:
                self.true_icon(
                text_name=f"Door open heater off {system_program} repeat={repeat}",icon_read=True,
                documentation_read=f' < {POWER_OFF}W')
            self.tester.das.digital_out[self.switch('DOOR')] = 1 # close door
            sleep(5)
            # check if all heaters on and power limit
            HEATERS =self.tester.das.digital_in[3,4,5,6,8]
            total_power = sum(int(power) for power, heater in zip(POWER_60, HEATERS) if heater)
            if total_power > POWER_LIMIT:
                self.compare_string(
                text_name=f"Check power {program} {system_program}",
                icon_read=total_power,
                documentation_read=f' > {POWER_LIMIT} W',
                report_create=10,
                )
                self.compare_list_icon(
                        text_name=f'Check all heater on [3,4,5,6,8] {program} {system_program} repeat={repeat} time_open={time_open_door}s time_close={time_close_door}s',
                        icon_read=HEATERS,
                        documentation_read=[0,0,0,0,0],
                        program_name=None,
                        report_create=0,
                    )
            else:
                self.true_icon(
                text_name=f"Check power {program} {system_program} repeat={repeat}",icon_read=True,
                documentation_read=f' < {POWER_LIMIT} W')
            self.set_temp_PT1000(25+repeat*10) # increase temp
        
        # SYSTEM STOPPED
        self.tester.device.touch[30].push() # stop
        sleep(1)
        self.tester.device.touch[90].push() # stop program
        sleep(3)
        self.tester.device.touch[92].push()  # remove steam cancel
        sleep(2)
        self.tester.device.touch[92].push()  # remove steam cancel
        sleep(2)
        self.tester.device.touch[29].push() # home
        self.steam_reduction()
        self.tester.das.digital_out[self.switch('DOOR')] = 0
        sleep(30)
        self.set_temp_PT1000(15) # set temp to 20
        self.tester.das.digital_out[self.switch('DOOR')] = 1
        # run program again
        self.standby_mode()
        self.find_menu(menu_find)
        self.tester.device.touch[51].push(system_index+1)  # system down
        if comboSystem:
            self.tester.device.touch[55].push(4) # mw power max

class Default_settings(test_base_factory(SET_MODEL, SET_BRAND)):
    
    def test_000_standby(self):
        ...
        #self.standby_mode()
    def test_001_save_image(self):
        self.tester.device.setLanguages(self.tester.doc.languages.index("EN"))
        im = self.grab_image(set_exposure=-2)
        self.saveImage(im, file="Craft", text_name="test")
    
    def test_002_camera_exposure(self):
        self.standby_mode()
        self.find_menu('AUTO_PROGRAMS')
        for ex in range(1,-7,-1):
            img = self.grab_image(set_exposure=ex)
            data_area = ["display", "all"]
            self.compare_text(
                f"Check settings default menu",
                self.crop_image(img, data_area),
                "test camera exposure",
                language="EN",
            )
    
    def test_003_test(self):
        for a in range(10):
            img = self.grab_image(-4)
            img_crop = self.crop_image(img,["display", "all"])
            self.compare_text(f'test 123',img_crop,'The camera enables you to check your food without opening the door. It will also be used for the app and AI functionalities.uring camera use, light color and intensity wThe camera enables you to check your food without opening the door. It will also be used for the app and AI functionalities.During camera use, light color and intensity will be optimized. To enable the camera, switch toggle on.ill be optimized. To enable the camera, switch toggle on.',threshold=0.9)
    def test_004_running_random_push_door_open(self):
        self.standby_mode()
        self.find_menu('HOME_OVEN')
        self.tester.device.encoder[0].push()
        img = self.grab_image(set_exposure=-1)
        if image_to_text(self.crop_image(img, ["oven_menu", "temp"])) != '180':
            self.tester.device.encoder[0].push()
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].rotate(-1)
        self.tester.device.encoder[0].rotate(-2)
        self.tester.device.encoder[0].push()
        sleep(5)
        for repeat in range(1000):
            print('repeat',repeat)
            self.tester.device.button[1].push()
            self.tester.device.encoder[0].rotate(1)
            self.tester.device.encoder[0].push()
            self.tester.das.digital_out[self.switch('DOOR')] = 0
            sleep(2)
            self.tester.das.digital_out[self.switch('DOOR')] = 1
            sleep(2)
            temp = 30+(repeat)
            if temp >250:
                temp = 200
            self.set_temp_PT1000(temp)
        self.tester.device.button[0].push()
    
    def test_005_check_power_combi_mw(self):
        program = 'Combi Microwave'
        menu_find='HOME_COMBI2'
        comboSystem = True
        if 'MF' in self.tester.doc.model.name and 'MW' in self.tester.doc.model.name:
            check_power_heaters_rand_open_door(self,comboSystem, program, menu_find)
            check_power_heaters_running_change_system(self,comboSystem, program, menu_find)
        else:
                self.text_name(f"Model {self.tester.doc.model.name} not have combi microwave program", report_create=20) 
                
    def test_006_check_power_Steam(self):
        program='Steam'
        menu_find = 'HOME_STEAM'
        comboSystem =True
        if 'SS' in self.tester.doc.model.name:
            check_power_heaters_rand_open_door(self,comboSystem, program, menu_find)
            check_power_heaters_running_change_system(self,comboSystem, program, menu_find)
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have steam program", report_create=20)
    
    def test_007_check_power_Combi_steam(self):
        program='Combi Steam'
        menu_find = 'HOME_COMBI1'
        comboSystem =True
        if 'MF_SS' in self.tester.doc.model.name:
            check_power_heaters_rand_open_door(self,comboSystem, program, menu_find)
            check_power_heaters_running_change_system(self,comboSystem, program, menu_find)
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have combi steam program", report_create=20)
    
    def test_008_check_power_Oven(self):
        program='Oven'
        menu_find = 'HOME_OVEN'
        comboSystem =False
        if 'MF' in self.tester.doc.model.name:
            check_power_heaters_rand_open_door(self,comboSystem, program, menu_find)
            check_power_heaters_running_change_system(self,comboSystem, program, menu_find)
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have oven program", report_create=20)
    
    def test_009_check_power_Microwave(self):
        program='Microwave'
        menu_find = 'HOME_MICROWAVE'
        comboSystem =False
        if 'MW' in self.tester.doc.model.name:
            check_power_heaters_rand_open_door(self,comboSystem, program, menu_find)
            check_power_heaters_running_change_system(self,comboSystem, program, menu_find)
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have microwave program", report_create=20)   