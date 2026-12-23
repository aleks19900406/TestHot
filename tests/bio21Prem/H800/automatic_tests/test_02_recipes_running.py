import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21Prem.H800 import dc,test_base_factory
from bio21Prem.data import SUPPORTED_MODELS
from bio21Prem.data import SELECT_EXECUTOR, TEMP_RANGE,DATA_ROOT,SET_BRAND
from random import randint

from time import time,sleep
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
from bio21Prem.H800 import DIGITAL_BOX_PATH
OVEN_TYPE = dc.Type.H800
OVEN_BRAND = getattr(dc.Brand,SET_BRAND)
OVEN_MODEL = dc.Model.MF_60
AllLevels = ['normal','minus','plus']
doc = Bio21Prem(OVEN_TYPE,OVEN_MODEL,OVEN_BRAND)
doc.configure(DATA_ROOT)

def digital_box_heaters_H800():  # get the program temperature from excel
    file_path = file_by_tag_and_extension(
        DIGITAL_BOX_PATH, "digital_box_in_out", "xlsx"
    )
    wb = xlrd.open_workbook(file_path)
    ws = wb.sheet_by_index(sheet_by_tag(wb, "H800"))
    get_parameters = tabular_sheet_to_dict(ws)
    return get_parameters

class AutoTestRecipesRunning():
    model :str
    def auto_recipes_running_intensity_normal(self):
        system_heaters = digital_box_heaters_H800()
        #self.device_off()
        self.standby_mode()
        self.auto_menu()
        self.count_len_running = []
        self.first_in_run = 0
        self.text_name(f'Intensity set to normal',report_create=15)
        for index,node in enumerate(self.tester.doc.menu_tree['strMainAuto',self.auto_recipes_index()]):
            self.walkRunning(str(node),node,system_heaters,SetLevel='normal',language_check=False)
            #if index == 20:
             #  break
        self.tester.device.button[0].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
        sleep(1)
    
    def auto_recipes_running_intensity_minus(self):
        system_heaters = digital_box_heaters_H800()
        #self.device_off()
        self.standby_mode()
        self.auto_menu()
        sleep(1)
        self.count_len_running = []
        self.first_in_run = 0
        self.text_name(f'Intensity set to minus',report_create=15)
        for index,node in enumerate(self.tester.doc.menu_tree['strMainAuto',self.auto_recipes_index()]):
            self.walkRunning(str(node),node,system_heaters,SetLevel='minus',language_check=False)
        self.tester.device.button[0].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))  
        sleep(1)
        
    def auto_recipes_running_intensity_plus(self):
        system_heaters = digital_box_heaters_H800()
        #self.device_off()
        self.standby_mode()
        self.auto_menu()
        sleep(1)
        self.count_len_running = []
        self.first_in_run = 0
        self.text_name(f'Intensity set to plus',report_create=15,)
        for index,node in enumerate(self.tester.doc.menu_tree['strMainAuto',self.auto_recipes_index()]):
            self.walkRunning(str(node),node,system_heaters,SetLevel='plus',language_check=False)
        self.tester.device.button[0].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN'))
        sleep(1)
        
def method_generator(function_name: str) -> MethodType:
    def auto_test(obj: AutoTestRecipesRunning) -> None:
        if function_name == 'auto_recipes_running_intensity_normal':
            obj.auto_recipes_running_intensity_normal()
        elif function_name == 'auto_recipes_running_intensity_minus':
            obj.auto_recipes_running_intensity_minus()
        elif function_name == 'auto_recipes_running_intensity_plus':
            obj.auto_recipes_running_intensity_plus()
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
                test_base_factory(eval(f"dc.Model.{models}"), getattr(dc.Brand, SET_BRAND)),
            ),
        )
        register_module_class(test_case, module)
        #print(dir(test_case))

set_up_test_classes([model.name for model in _Bio21PremBase.Model],['auto_recipes_running_intensity_normal','auto_recipes_running_intensity_minus','auto_recipes_running_intensity_plus'],AutoTestRecipesRunning)


