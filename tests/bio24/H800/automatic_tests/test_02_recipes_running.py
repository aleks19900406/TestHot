import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio24.H800 import dc,test_base_factory
from bio24.data import SUPPORTED_MODELS
from bio24.data import DATA_ROOT,SET_BRAND,SELECT_EXECUTOR, TEMP_RANGE,SKIP_MODEL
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
from tester._device._bio24._device import _Bio24Base
from typing import Callable, cast
from tester._doc._bio24 import Bio24
from bio24.H800 import DIGITAL_BOX_PATH
OVEN_TYPE = dc.Type.H800
OVEN_BRAND = getattr(dc.Brand,SET_BRAND)
OVEN_MODEL = dc.Model.MF_60
AllLevels = ['normal','minus','plus']
doc = Bio24(OVEN_TYPE,OVEN_MODEL,OVEN_BRAND)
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
        menu_recipes = self.tester.doc.menu_tree["strMainAuto",1]
        if menu_recipes is None:
            menu_recipes =self.tester.doc.menu_tree["strMainAuto",0]
        for index, node in enumerate(menu_recipes):
            self.walkRunning(str(node),node,system_heaters,SetLevel='normal',language_check=False)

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
        menu_recipes = self.tester.doc.menu_tree["strMainAuto",1]
        if menu_recipes is None:
            menu_recipes =self.tester.doc.menu_tree["strMainAuto",0]
        for index, node in enumerate(menu_recipes):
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
        menu_recipes = self.tester.doc.menu_tree["strMainAuto",1]
        if menu_recipes is None:
            menu_recipes =self.tester.doc.menu_tree["strMainAuto",0]
        for index, node in enumerate(menu_recipes):
            self.walkRunning(str(node),node,system_heaters,SetLevel='plus',language_check=False)
            #if index == 20:
              # break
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

set_up_test_classes([model.name for model in _Bio24Base.Model],['auto_recipes_running_intensity_normal','auto_recipes_running_intensity_minus','auto_recipes_running_intensity_plus'],AutoTestRecipesRunning)


