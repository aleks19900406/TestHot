import os
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from bio21Prem.H800 import dc,test_base_factory
from bio21Prem.data import SUPPORTED_MODELS
from bio21Prem.data import DATA_ROOT,SET_BRAND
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
OVEN_BRAND =  dc.Brand.DEFAULT
OVEN_MODEL =  dc.Model.MF_60
doc = Bio21Prem(OVEN_TYPE,OVEN_MODEL,OVEN_BRAND)
doc.configure(DATA_ROOT)
auto_function = 'auto_recipes'

class AutoTestRecipes():
    model:str 
    for languages in [f'{lang}'for lang in doc.languages]:
        exec(f"def {auto_function}_{languages}(self,lang): self.{auto_function}(lang)")
    
    def auto_recipes(self,lang):
        #self.device_off()
        self.standby_mode()
        self.tester.device.setLanguages(self.tester.doc.languages.index(lang)) 
        self.auto_menu()
        self.count_len = []
        self.first_in = 0
        for index,node in enumerate(self.tester.doc.menu_tree['strMainAuto',self.auto_recipes_index()]):
            self.walk_recipes(str(node),node,lang,device_G800=True)
            #if index == 20:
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


set_up_test_classes([model.name for model in _Bio21PremBase.Model],[f'{auto_function}_{lang}'for lang in doc.languages],AutoTestRecipes)
