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

TEST_LANG_ONE = False
auto_function = "auto_programs"
class AutoTestRecipes:
    model: str

    def auto_programs(self, lang):
        #self.standby_mode()
        self.device_off()
        self.standby_mode()
        self.set_language_manual(lang)  
        self.find_menu('EXTRAS_AUTO')
        menu_auto_recipes(self,lang,menu_check='prerunning')

        
def generate_language_tests(all_models, languages, auto_function_name, class_name):
    def find_language_string(lang_string):
        match = re.search(r'([a-z]{2}(?:_[A-Z]{2})?)$', lang_string)
        return match.group(1) if match else None

    def method_generator(function_name: str) -> MethodType:
        def auto_test(self) -> None:
            lang = find_language_string(function_name).replace('_', '-')
            if hasattr(self, auto_function_name):
                func = getattr(self, auto_function_name)
                func(lang)
            else:
                raise AttributeError(f"No method found: {auto_function_name}")
        return auto_test

    # Add methods like , auto_function_zh_TW, etc.
    for lang in languages:
        safe_lang = lang.replace("-", "_")
        def create_lang_method(self, lang=lang):
            getattr(self, auto_function_name)(lang)
        setattr(class_name, f"{auto_function_name}_{safe_lang}", create_lang_method)

    # Now set up classes
    module = get_module(__name__)
    for index, model in enumerate(all_models):
        if model in MODEL_SKIPPED_E:
            continue
        method_names = [f"{lang.replace('-', '_')}" for lang in languages]
        attributes = {
            "model": model,
            **get_parametrized_methods_array(
                method_generator, method_names, [[s.strip()] for s in method_names]
            ),
        }
        name_suffix = f"_{index}" if index >= 10 else ""
        test_case = create_test_case(
            f"M{eval(f'_Bio25Base.ModelE.{model}.value')}_{model}{name_suffix}",
            attributes,
            (
                class_name,
                test_base_factory(eval(f"dc.ModelE.{model}"), dc.Brand.DEFAULT),
            ),
        )
        register_module_class(test_case, module)

generate_language_tests([model.name for model in _Bio25Base.ModelE],  [f"{auto_function}_{lang.replace('-', '_')}" for lang in doc.languages],
                            auto_function, AutoTestRecipes)