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
    "Reheat_programs_recipes",
    "Drying_programs_recipes",
    "Defrost_programs_recipes",
]
TEST_LANG_ONE = False  


class AutoTest:
    model: str
    def Reheat_programs_recipes(self):
        self.device_off()
        #self.standby_mode()
        lang ='en'
        self.set_language_manual(lang)  
        #self.find_menu('EXTRAS_WARMING')
        #self.tester.device.touch[85].push()  # go to program reheat programs    
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.standby_mode()
            self.find_menu('EXTRAS_WARMING')
            self.tester.device.setLanguages(lang_index)
            menu_auto_recipes(self,lang,menu_check='prerunning',recipes_name='REHEAT')
            self.tester.device.touch[29].push(1)  # home
    
    def Drying_programs_recipes(self):
        self.device_off()
        #self.standby_mode()
        lang ='en'
        self.set_language_manual(lang)  
        #self.find_menu('EXTRAS_PRESERVING')
        #self.tester.device.touch[85].push()  # go to program reheat programs
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.standby_mode()
            self.find_menu('EXTRAS_PRESERVING')
            self.tester.device.setLanguages(lang_index)
            menu_auto_recipes(self,lang,menu_check='prerunning',recipes_name='DEHYDRATION')
            self.tester.device.touch[29].push(1)  # home
    
    def Defrost_programs_recipes(self):
        self.device_off()
        #self.standby_mode()
        lang ='en'
        self.set_language_manual(lang)  
        #self.find_menu('EXTRAS_DEFROST')
        #self.tester.device.touch[85].push()  # go to program reheat programs
        for lang_index,lang in enumerate(self.tester.doc.languages):
            self.standby_mode()
            self.find_menu('EXTRAS_DEFROST')
            self.tester.device.setLanguages(lang_index)
            menu_auto_recipes(self,lang,menu_check='prerunning',recipes_name='DEFROST')
            self.tester.device.touch[29].push(1)  # home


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
