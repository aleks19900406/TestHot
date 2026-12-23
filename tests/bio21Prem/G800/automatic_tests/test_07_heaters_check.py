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
device_G800 = True
doc.configure(DATA_ROOT)
power_meddle = ['180','360','600','750']
def digital_box_heaters_G800():  # get the program temperature from excel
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


class HeatersCheckRunning():
    model :str
    REPEAT_TEST = 3

    def running_mode_changing_system(self):
        """
        Go to running mode and change system. Check if heater is turn on correctly
        """
        self.standby_mode()
        self.set_temp_PT1000(30)
        system_heaters = digital_box_heaters_G800()
        self.tester.walker.current = self.tester.doc.menu_tree 
        self.w = self.tester.walker 
        [self.w.walk(node)for  node in self.tester.doc.menu_tree['strMainSettings',0] if 'strSettingsHeatingSystems' in node.name]
        self.tester.device.encoder[0].push()
        self.tester.device.encoder[0].rotate(-1)
        self.tester.device.encoder[0].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        for repeat in range(self.REPEAT_TEST):
            self.text_name(f'Changing heaters in running mode repeat={repeat}',report_create=20)
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree 
            [self.w.walk(node)for  node in self.tester.doc.menu_tree['strMainManual',0]if 'strSubBottomTop1' in node.name ]
            self.tester.device.button[11].push()
            self.tester.device.encoder[0].push()
            sleep(10)
            for  index,node in enumerate(self.tester.doc.menu_tree['strMainManual',0].children):
                menu_name = node.name.replace('str','')
                if menu_name not in ['MainAuto','SubMicrowave1','SubMicroLargeGrillFan1','SubHotAirMicrowave1','Pizza']:
                    self.check_heater_system_if_available(menu_name, system_heaters) # check preheat heaters
                    self.tester.device.encoder[0].push(2)
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].push()
                    sleep(10)
                        
            self.tester.device.button[0].push()
        self.tester.device.button[0].push()
            
  
    def preheat_start_system(self):
        """
        In pre running mode turn on preheat. Start the program then in running mode check if preheat heaters work correctly. Then in
        running mode turn off the preheat and check if heaters work correctly for specific selected system.
        """
        self.standby_mode()
        self.set_temp_PT1000(30)
        system_heaters = digital_box_heaters_G800()
        self.tester.walker.current = self.tester.doc.menu_tree 
        self.w = self.tester.walker 
        [self.w.walk(node)for  node in self.tester.doc.menu_tree['strMainSettings',0] if 'strSettingsHeatingSystems' in node.name]
        self.tester.device.encoder[0].push()
        self.tester.device.encoder[0].rotate(-1)
        self.tester.device.encoder[0].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        for repeat in range(self.REPEAT_TEST):
            self.text_name(f'Preheat start check system repeat={repeat}',report_create=20)
            self.w = self.tester.walker
            self.tester.walker.current = self.tester.doc.menu_tree 
            [self.w.walk (node)for  node in self.tester.doc.menu_tree['strMainManual',0]if 'strSubBottomTop1' in node.name ]
            for  index,node in enumerate(self.tester.doc.menu_tree['strMainManual',0].children):
                menu_name = node.name.replace('str','')
                if menu_name not in ['MainAuto','SubMicrowave1','SubMicroLargeGrillFan1','SubHotAirMicrowave1','Pizza']:
                    self.tester.device.button[6].push()
                    self.tester.device.button[11].push()
                    self.tester.device.encoder[0].push()
                    sleep(10)
                    self.text_name('Check preheat',report_create=20)
                    self.check_all_heaters('P', system_heaters) # check preheat preheat
                    self.tester.device.button[6].push()
                    sleep(10)
                    self.text_name(f'Check heaters {node.name}',report_create=20)
                    self.check_heater_system_if_available(menu_name, system_heaters) # check preheat heaters
                    self.tester.device.button[11].push()
                    self.tester.device.encoder[0].push()
                    self.rotate_right(1)
            self.tester.device.button[0].push()
        self.tester.device.button[0].push()
       
    def combimw_start_random_change_system(self):
        """
        In pre running mode select cmw system. Then go to running mode and randum change system check if heaters work correctly.
        """
        if self.model == 'CMW_60' or self.model =='CMWPY_60' or self.model == 'CMW_45' or self.model =='CMWPY_45' or self.model == 'T3IN1_45':
            self.standby_mode()
            self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
            #self.tester.walker.current = self.tester.doc.menu_tree 
            #self.w = self.tester.walker 
            #[self.w.walk(node)for  node in self.tester.doc.menu_tree['strMainSettings',0] if 'strSettingsHeatingSystems' in node.name]
            #self.tester.device.button[0].push()
            self.set_temp_PT1000(30)
            system_heaters = digital_box_heaters_G800()
            ### set system HotAirMicrowave or MicroLargeGrillFan or Microwave
            for repeat in range(10):
                system_begin =randint(7,9)
                self.tester.device.button[0].push()
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(system_begin)
                self.tester.device.encoder[0].push()
                system_name =[node.name for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if index == system_begin][0]
                self.text_name(f'Begin start MW system {system_name} repeat={repeat}',report_create=20)
                self.tester.device.button[11].push()
                sleep(10)
                system_name_clean = system_name.replace('str','')
                self.check_heater_system_if_available(system_name_clean, system_heaters) # check preheat heaters
                system_max = [index for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if 'strMainAuto' in node.name][0]
                system =randint(1,system_max-system_begin-1)
                self.tester.device.encoder[0].push(2)
                if repeat % 2 == 0:
                    self.tester.device.encoder[0].rotate(system)
                    system_name_running =[node.name for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if index == system_begin+system][0]
                else:
                    self.tester.device.encoder[0].rotate(-system)
                    system_name_running =[node.name for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if index == system_begin-system][0]
                self.tester.device.encoder[0].push()
                sleep(10)
                system_name_running_clean = system_name_running.replace('str','')
                self.check_heater_system_if_available(system_name_running_clean, system_heaters) # check preheat heaters
                self.tester.device.button[0].push()
                sleep(1)
            self.tester.device.button[0].push()
        else:
            self.text_name(f'Model {self.model} not have microwave menu ',report_create=30)
    
    def start_eco_system_running_change_to_other_system(self): 
        """
        In pre running select ECO program. Then in running mode randum change system and check if heaters work correctly.
        """
        self.standby_mode()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        #self.tester.walker.current = self.tester.doc.menu_tree 
        #self.w = self.tester.walker 
        #[self.w.walk(node)for  node in self.tester.doc.menu_tree['strMainSettings',0] if 'strSettingsHeatingSystems' in node.name]
        #self.tester.device.button[0].push()
        self.set_temp_PT1000(30)
        system_heaters = digital_box_heaters_G800()
        ### set system HotAirMicrowave or MicroLargeGrillFan or Microwave
        ECO_system =[index for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if 'strSubECOHotAir1' in node.name][0]
        for repeat in range(self.REPEAT_TEST):
            self.text_name(f'test repeat={repeat}',report_create=40)
            ECO_system =[index for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if 'strSubECOHotAir1' in node.name][0]
            for system_change in range(ECO_system):
                self.text_name(f'Start with ECO system and change to the other system in running mode',report_create=5)
                self.tester.device.button[0].push()
                self.tester.device.encoder[0].push()
                self.tester.device.encoder[0].rotate(ECO_system)
                self.tester.device.encoder[0].push()
                self.tester.device.button[11].push()
                self.tester.device.encoder[0].push()
                sleep(10)
                ECO_system_name =[node.name for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if index == ECO_system][0]
                eco_name_clean = ECO_system_name.replace('str','')
                self.check_heater_system_if_available(eco_name_clean, system_heaters) # check preheat heaters
                self.tester.device.encoder[0].push(2)
                self.tester.device.encoder[0].rotate(-(ECO_system-system_change))
                system_name_running =[node.name for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if index == system_change][0]
                self.tester.device.encoder[0].push()
                self.tester.device.button[12].push()
                sleep(10)
                system_name_running_clean = system_name_running.replace('str','')
                self.check_heater_system_if_available(system_name_running_clean, system_heaters) # check preheat heaters
                self.tester.device.button[0].push()
                sleep(1)
            ECO_system_name =[node.name for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if index == ECO_system][0]
            system_max = [index for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if 'strMainAuto' in node.name][0]   
            for system_change in range(system_max):
                self.text_name(f'Start with ECO system and change to the other system in running mode',report_create=5)
                self.tester.device.button[0].push()
                self.tester.device.encoder[0].push()
                system_begin =randint(0,system_max-1)
                ECO_system_index =[index for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if 'strSubECOHotAir1' in node.name][0]
                if system_begin == ECO_system_index:
                    system_begin =system_begin-1
                self.tester.device.encoder[0].rotate(system_begin)
                self.tester.device.encoder[0].push()
                self.tester.device.button[11].push()
                self.tester.device.encoder[0].push()
                # check randum select system
                sleep(10)
                system_name =[node.name for  index, node in enumerate(self.tester.doc.menu_tree['strMainManual',0])if index == system_begin][0]
                system_name_clean = system_name.replace('str','')
                self.check_heater_system_if_available(system_name_clean, system_heaters) # check preheat heaters
                # check EcoSystem
                self.tester.device.encoder[0].push(2)
                self.tester.device.encoder[0].rotate((ECO_system-system_begin))
                self.tester.device.encoder[0].push()
                sleep(10)
                eco_name_clean = ECO_system_name.replace('str','')
                self.check_heater_system_if_available(eco_name_clean, system_heaters) # check preheat heaters
                
                self.tester.device.button[0].push()
                sleep(1)
        self.tester.device.button[0].push()

def method_generator(function_name: str) -> MethodType:
    def auto_test(obj: HeatersCheckRunning) -> None:
        if function_name == 'running_mode_changing_system':
            obj.running_mode_changing_system()
        elif function_name == 'preheat_start_system':
            obj.preheat_start_system()
        elif function_name == 'combimw_start_random_change_system':
            obj.combimw_start_random_change_system()
        
        elif function_name == 'start_eco_system_running_change_to_other_system':
            obj.start_eco_system_running_change_to_other_system()
     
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

set_up_test_classes([model.name for model in _Bio21PremBase.Model],['running_mode_changing_system','preheat_start_system','combimw_start_random_change_system','start_eco_system_running_change_to_other_system'],HeatersCheckRunning)


