import os
import re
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
from tester._doc._bio25 import Bio25
from tester._device._bio25._device import _Bio25Base
from bio25.CraftF import dc,test_base_factory
from bio25 import DIGITAL_BOX_PATH
from bio25.data import DATA_ROOT, SELECT_EXECUTOR, TEMP_RANGE,MODEL_SKIPPED_F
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
import re
from tester.helpers.reader.engine import TesseractReader


AllLevels = ["normal", "minus", "plus"]
OVEN_TYPE = dc.Type.CraftF
OVEN_BRAND = dc.Brand.DEFAULT
OVEN_MODEL = dc.ModelF.P_MF_SS_MW_60
doc = Bio25(OVEN_TYPE, OVEN_MODEL, OVEN_BRAND)
doc.configure(DATA_ROOT)
function = ["Defrost_programs","Reheat_programs","Combi_microwave","Microwave","Oven","Steam","Combi_steam","Auto_programs"]

class AutoTestRunning:
    model: str

    def Defrost_programs(self):
        self.defrost_auto_program_running()

    def Reheat_programs(self):
        self.reheat_auto_program_running()
    
    def Combi_microwave(self):
        self.combi_microwave_running()
    
    def Microwave(self):
        self.microwave_running()
        
    def Oven(self):
        self.oven_running()
        
    def Steam(self):
        self.steam_running()
        
    def Combi_steam(self):
        self.combi_steam_running()
    
    def Auto_programs(self):
        self.auto_programs_running()

def generate_language_tests(all_models, all_function, class_name):

    def method_generator(function_name: str) -> MethodType:
        def auto_test(obj: AutoTestRunning) -> None:
            if hasattr(obj, function_name):
                getattr(obj, function_name)()
            else:
                raise AttributeError(f"{obj.__class__.__name__} has no method '{function_name}'")
        return auto_test

    # Add methods like , auto_function_zh_TW, etc.
    # Now set up classes
    module = get_module(__name__)
    for index, model in enumerate(all_models):
        if model in MODEL_SKIPPED_F:
            continue
        attributes = {
            "model": model,
            **get_parametrized_methods_array(
                method_generator, all_function, [[s.strip()] for s in all_function]
            ),
        }
        name_suffix = f"_{index}" if index >= 10 else ""
        test_case = create_test_case(
            f"M{eval(f'_Bio25Base.ModelF.{model}.value')}_{model}{name_suffix}",
            attributes,
            (
                class_name,
                test_base_factory(eval(f"dc.ModelF.{model}"), dc.Brand.DEFAULT),
            ),
        )
        register_module_class(test_case, module)

generate_language_tests([model.name for model in _Bio25Base.ModelF],
                        function, AutoTestRunning)