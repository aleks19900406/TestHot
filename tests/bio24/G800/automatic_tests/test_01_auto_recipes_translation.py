import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio24.G800 import dc,test_base_factory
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
OVEN_TYPE = dc.Type.G800
OVEN_BRAND = getattr(dc.Brand,SET_BRAND)
OVEN_MODEL = dc.Model.MF_60
doc = Bio24(OVEN_TYPE,OVEN_MODEL,OVEN_BRAND)
doc.configure(DATA_ROOT)
auto_function = 'auto_recipes'

class AutoTestRecipes():
    model:str 
    for languages in [f'{lang}'for lang in doc.languages]:
        exec(f"def {auto_function}_{languages}(self,lang): self.{auto_function}(lang)")
    
    def auto_recipes(self,lang):
        #self.device_off()
        print(self.tester.doc.type.name)
        self.standby_mode()
        self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
        self.auto_menu(device_G800=True)
        self.count_len = []
        self.first_in = 0
        menu_recipes = self.tester.doc.menu_tree["strMainAuto",1]
        if menu_recipes is None:
            menu_recipes =self.tester.doc.menu_tree["strMainAuto",0]
        for index,node in enumerate(menu_recipes):
            self.walk_recipes(str(node),node,lang,device_G800=True)
            #if index == 30:
             #  break
        self.tester.device.button[0].push()
        self.tester.device.setLanguages(self.tester.doc.languages.index('EN')) 
        sleep(1)
    
def method_generator(function_name: str) -> MethodType:
    def auto_test(obj: AutoTestRecipes) -> None:
        for function_lang in [f'{auto_function}_{lang}'for lang in doc.languages]:
            if function_name == function_lang:
                exec(f"obj.{function_lang}(function_lang.replace(f'{auto_function}_',''))")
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


set_up_test_classes([model.name for model in _Bio24Base.Model],[f'{auto_function}_{lang}'for lang in doc.languages],AutoTestRecipes)


