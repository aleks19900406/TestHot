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

OVEN_TYPE = dc.Type.Elements
OVEN_BRAND = dc.Brand.DEFAULT
OVEN_MODEL = dc.ModelE.P_MF_SS_MW_PY_ALL_60
doc = Bio25(OVEN_TYPE, OVEN_MODEL, OVEN_BRAND)
doc.configure(DATA_ROOT)
function = ["Steam","Combi_steam","Oven","Combi_microwave","Microwave","Non_food","Warming","Preserving","Cool_down","Defrost"]

def check_system_parameters(self,comboSystem,program):
    viewDisplay = 'program_combo' if comboSystem else 'program_normal'
    sleep(1)
    # Default touch indices
    time_middle = 59 if comboSystem else 46
    touch_system_down = 51 if comboSystem else 40
    touch_system_up = 52 if comboSystem else 41
    # -------------- Check default parameters
    if program not in ['Combi Microwave', 'Microwave']:
        self.tester.device.touch[time_middle].push()  # time middle
        sleep(1)
    for system_program in self.tester.doc.system_programs(program):
        self.text_name(f"Check parameters proposed {system_program}", report_create=20)
        img = self.grab_image(-7)
        # Grab parametersq
        self.grab_temperature(img, system_program, image_area=[viewDisplay, 'temp'], state='Proposed')
        if comboSystem:
            self.grab_moisture_power(img, system_program, image_area=[viewDisplay, 'moist_power'], state='Proposed')

        convert_min = system_program in ['Microwave', 'MicrowaveDefrost']
        self.grab_duration_time(img, system_program, image_area=[viewDisplay, 'time'], state='Proposed', convert_min=convert_min)

        self.tester.device.touch[touch_system_down].push()  # system down

    # Move system up after proposed check
    self.tester.device.touch[touch_system_up].push(15)

    # -------------- Check min/max parameters
    for index,system_program in enumerate(self.tester.doc.system_programs(program)):
        #if index == 4:
         #   break
        self.text_name(f"Check parameters min,max {system_program}", report_create=20)

        # Set minimum
        self.set_time_manual('1:00', combo_system=comboSystem)

        # Slide temperature/power
        slide_temp = 8 if comboSystem else 5
        self.tester.device.touch[slide_temp].slide(repeat=20, scroll_rotate=True, scroll_direction=True, slide_speed='fast')

        # Slide moisture/power if combo
        if comboSystem:
            self.tester.device.touch[9].slide(repeat=10, scroll_rotate=True, scroll_direction=True, slide_speed='fast')

        # Slide duration
        slide_other = 10 if comboSystem else 6
        self.tester.device.touch[slide_other].slide(repeat=20, scroll_rotate=True, scroll_direction=True, slide_speed='fast')

        sleep(1)
        img = self.grab_image(-8)

        # Grab min temperature/moisture
        self.grab_temperature(img, system_program, image_area=[viewDisplay, 'temp'], state='MIN')
        if comboSystem:
            self.grab_moisture_power(img, system_program, image_area=[viewDisplay, 'moist_power'], state='MIN')

        # Grab duration time (min/max)
        convert_min = system_program in ['Microwave', 'MicrowaveDefrost']
        self.grab_duration_time(img, system_program, image_area=[viewDisplay, 'time'], state='MIN', convert_min=convert_min)
        self.find_max_low_duration(system_program, convert_min=convert_min, combo_system=comboSystem, state='MAXLOW')

        # Define parameters for each system_program
        program_params = {
            'Microwave': {
                'read_parameter': ['90', '180', '360', '600', '750', '1000'],
                'states': ['MAXLOW', 'MAXLOW', 'MAXLOW', 'MAXLOW', 'MAXMID', 'MAXHIGH']
            },
            'MicrowaveDefrost': {
                'read_parameter': ['90', '180'],
                'states': ['MAXLOW', 'MAXLOW']
            }
        }

        # Process only if system_program is in the dictionary
        if system_program in program_params:
            params = program_params[system_program]
            for read_val, state in zip(params['read_parameter'], params['states']):
                img = self.grab_image(-7)
                self.grab_power(img, system_program, image_area=[viewDisplay, 'temp'], read_parameter=read_val)
                self.grab_duration_time(img, system_program, image_area=[viewDisplay, 'time'], state=state, convert_min=True)
                self.tester.device.touch[42].push()  # power mw
        else:
            # Non-microwave handling
            img = self.grab_image(-7)
            status = self.grab_duration_time(img, system_program, image_area=[viewDisplay, 'time'], state='MAXLOW')
            touch_temp_up = 54 if comboSystem else 42
            self.tester.device.touch[touch_temp_up].push()
            if not status:
                self.find_max_low_duration(system_program, combo_system=comboSystem, state='MAXHIGH')
            img = self.grab_image(-7)
            self.grab_duration_time(img, system_program, image_area=[viewDisplay, 'time'], state='MAXHIGH')

        # Set max temperature/moisture
        #slide_rotate = system_program not in ['Microwave', 'MicrowaveDefrost']
        self.tester.device.touch[slide_temp].slide(repeat=20, scroll_rotate=False, scroll_direction=True, slide_speed='fast')
        if comboSystem:
            self.tester.device.touch[9].slide(repeat=10, scroll_rotate=False, scroll_direction=True, slide_speed='fast')

        img = self.grab_image(-7)
        self.grab_temperature(img, system_program, image_area=[viewDisplay, 'temp'], state='MAX')
        if comboSystem:
            self.grab_moisture_power(img, system_program, image_area=[viewDisplay, 'moist_power'], state='MAX')

        # Move system down after max check
        self.tester.device.touch[touch_system_down].push()
    self.tester.device.touch[29].push()  # home button

def check_system_parameters_extra(self,programCombo,program,buttonStart= 86):
    ## check proposed parameters
    for index, system_program in enumerate(self.tester.doc.system_programs(program)):
        comboSystem = system_program in programCombo
        viewDisplay = 'program_combo' if comboSystem else 'program_normal'
        
        self.tester.device.touch[buttonStart+index].push()  # go to program
        sleep(3)
        ## check proposed parameters
        if self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['CANBEUNLIMITED'] =='YES':
            time_middle = 59 if comboSystem else 46
            self.tester.device.touch[time_middle].push()  # push time middle
            sleep(2)
        self.text_name(f"Check parameters proposed {system_program}", report_create=20)
        img = self.grab_image(-7)
        # Grab parameters
        self.grab_temperature(img, system_program, image_area=[viewDisplay, 'temp'], state='Proposed')
        if comboSystem:
            self.grab_moisture_power(img, system_program, image_area=[viewDisplay, 'moist_power'], state='Proposed')
        convert_min = system_program in ['Microwave', 'MicrowaveDefrost']
        self.grab_duration_time(img, system_program, image_area=[viewDisplay, 'time'], state='Proposed', convert_min=convert_min)
        
        self.text_name(f"Check parameters min,max {system_program}", report_create=20)
        ############# check min parameters
        # Slide temperature/power
        slide_temp = 8 if comboSystem else 5
        slide_rotate = system_program in ['Microwave', 'MicrowaveDefrost']
        self.tester.device.touch[slide_temp].slide(repeat=20, scroll_rotate=True, scroll_direction=True, slide_speed='fast')
        # Slide moisture/power if combo
        if comboSystem:
            self.tester.device.touch[9].slide(repeat=10, scroll_rotate=True, scroll_direction=True, slide_speed='fast')
        # Slide duration
        slide_other = 10 if comboSystem else 6
        self.tester.device.touch[slide_other].slide(repeat=25, scroll_rotate=True, scroll_direction=True, slide_speed='fast')
        img = self.grab_image(-7)
        self.grab_temperature(img, system_program, image_area=[viewDisplay, 'temp'], state='MIN')
        if comboSystem:
            self.grab_moisture_power(img, system_program, image_area=[viewDisplay, 'moist_power'], state='MIN')
        convert_min = system_program in ['Microwave', 'MicrowaveDefrost']
        self.grab_duration_time(img, system_program, image_area=[viewDisplay, 'time'], state='MIN', convert_min=convert_min)
        ############# check max parameters
        #self.text_name(f"Check parameters max {system_program}", report_create=20)
        # Slide temperature/power
        slide_temp = 8 if comboSystem else 5
        slide_rotate = system_program not in ['Microwave', 'MicrowaveDefrost']
        self.tester.device.touch[slide_temp].slide(repeat=20, scroll_rotate=False, scroll_direction=True, slide_speed='fast')
        # Slide moisture/power if combo
        if comboSystem:
            self.tester.device.touch[9].slide(repeat=10, scroll_rotate=False, scroll_direction=True, slide_speed='fast')
        # SET duration
        self.find_max_low_duration(system_program, combo_system=comboSystem, state='MAXLOW')
        img = self.grab_image(-7)
        self.grab_temperature(img, system_program, image_area=[viewDisplay, 'temp'], state='MAX')
        if comboSystem:
            self.grab_moisture_power(img, system_program, image_area=[viewDisplay, 'moist_power'], state='MAX')
            
            self.grab_duration_time(img, system_program, image_area=[viewDisplay, 'time'], state='MAXLOW',convert_min=convert_min)
        
        self.tester.device.touch[30].push()  # program back
        sleep(3)
    self.tester.device.touch[29].push()  # home button

class AutoTest:
    model: str

    def Steam(self):
        if 'SS' in self.tester.doc.model.name:
            self.standby_mode()
            self.find_menu('HOME_STEAM')
            check_system_parameters(self,comboSystem=True,program='Steam')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have steam program", report_create=20)
    def Combi_steam(self):
        if 'MF_SS' in self.tester.doc.model.name:
            self.standby_mode()
            self.find_menu('HOME_COMBI1')
            check_system_parameters(self,comboSystem=True,program='Combi Steam')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have combi steam program", report_create=20)
    def Oven(self):
        if 'MF' in self.tester.doc.model.name:
            self.standby_mode()
            self.find_menu('HOME_OVEN')
            check_system_parameters(self,comboSystem=False,program='Oven')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have oven program", report_create=20)    
    def Combi_microwave(self):
        if 'MF' in self.tester.doc.model.name and 'MW' in self.tester.doc.model.name:
            self.standby_mode()
            self.find_menu('HOME_COMBI2')
            check_system_parameters(self,comboSystem=True,program='Combi Microwave')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have combi microwave program", report_create=20)    
    def Microwave(self):
        if 'MW' in self.tester.doc.model.name:
            self.standby_mode()
            self.find_menu('HOME_MICROWAVE')
            check_system_parameters(self,comboSystem=False,program='Microwave')
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have microwave program", report_create=20)   
    
    def Non_food(self):
        program = 'Non-food'
        self.standby_mode()
        self.find_menu('EXTRAS_NONFOOD')
        programCombo = ['Oshibori'] # must be list
        buttonStart = 85  # start with button in extra menu
        check_system_parameters_extra(self,programCombo,program,buttonStart)

    def Warming(self):
        program ="Warming"
        self.standby_mode()
        self.find_menu('EXTRAS_WARMING')
        programCombo = ['HotAir+SteamReheat'] # must be list
        check_system_parameters_extra(self,programCombo,program)
            
    def Preserving(self):
        program ="Preserving"
        self.standby_mode()
        self.find_menu('EXTRAS_PRESERVING')
        programCombo = [None] # must be list
        check_system_parameters_extra(self,programCombo,program)
    def Cool_down(self):
        program ="FastCool"
        self.standby_mode()
        self.find_menu('EXTRAS_COOL')
        # Grab parameters default
        img = self.grab_image(-7)
        self.grab_moisture_power(img, program, image_area=['cool_down', 'temp'], state='Proposed')
        # Grab parameters minimum
        self.tester.device.touch[9].slide(repeat=10, scroll_rotate=True, scroll_direction=True, slide_speed='fast')
        sleep(2)
        img = self.grab_image(-7)
        self.grab_moisture_power(img, program, image_area=['cool_down', 'temp'], state='MIN')
        # Grab parameters maxsimum
        self.tester.device.touch[9].slide(repeat=10, scroll_rotate=False, scroll_direction=True, slide_speed='fast')
        sleep(2)
        img = self.grab_image(-7)
        self.grab_moisture_power(img, program, image_area=['cool_down', 'temp'], state='MAX')
    def Defrost(self):
        program ="Defrost"
        self.standby_mode()
        self.find_menu('EXTRAS_DEFROST')
        programCombo = ['SteamDefrost']
        check_system_parameters_extra(self,programCombo,program)        
    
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
