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
import math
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
from random import randint
from .auto_recipes import menu_auto_recipes
OVEN_TYPE = dc.Type.Elements
OVEN_BRAND = dc.Brand.DEFAULT
OVEN_MODEL = dc.ModelE.P_MF_SS_MW_PY_ALL_60
doc = Bio25(OVEN_TYPE, OVEN_MODEL, OVEN_BRAND)
doc.configure(DATA_ROOT)
function = [
    "Steam_running",
    "Combi_steam_running",
    "Oven_running",
    "Combi_microwave_running",
    "Microwave_running",
    "Non_food_running",
    "Warming_running",
    "Preserving_running",
    "Defrost_running",
    "Reheat_programs_running",
    "Drying_programs_running",
    "Defrost_programs_running",
    "Auto_recipes_running",
]

power_map = {
    2000: [1000],
    1500: [750],
    1200: [600, 180, 90],
    725: [360],
}


def read_frequency(self, retries=5):
    for _ in range(retries):
        try:
            raw_value = self.tester.das.read_pwm[0].get("f")
            freq = float(raw_value)

            # Reject invalid values
            if not math.isfinite(freq):
                raise ValueError(f"Invalid frequency: {freq}")

            if freq < 0:
                raise ValueError(f"Negative frequency: {freq}")

            return freq

        except Exception as e:  # also DASServiceError: the DAS refuses the read when the signal is not valid (duty over 255)
            print(f"Invalid frequency read: {e}")

        sleep(0.5)

    return None



def convert_running_time(self,system_program,read_set_time,microwave_system=False):
    minutes, seconds = map(int, read_set_time.split(':'))
    
    time = self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['MAXHIGH']
    if time == '-':
        time = self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['MAXLOW']
    seconds -= 1
    if seconds < 0:
        seconds = 59
        minutes -= 1
    if microwave_system:
        if seconds >= 60:
            seconds = seconds - 60
            minutes = 1
        read_time_down = f"{minutes:02d} {seconds:02d}"
    elif int(time[0:2]) < 2:
        seconds_delay = 53
        read_time_down = f"{seconds:02d} {seconds_delay:02d}"
    else:
        read_time_down = f"{minutes:02d} {seconds:02d}"
    return read_time_down

def image_to_text(image_arr,lang ='EN'):
    reader = TesseractReader(preprocessing=True)
    text_proc = reader.get_text(image_arr,lang)
    return text_proc

def check_parameters_heaters_running(self,system_program,comboSystem,read_set_temp,read_set_time,read_set_moisture):
    system_heaters = self.digital_box_heaters()
    microwave_system = system_program in ['Microwave', 'MicrowaveDefrost']
    self.text_name(f"Check parameters temp, time, power,moisture and heaters{system_program}", report_create=10)
    #### running menu read time temp set and moisture/power
    img = self.grab_image(set_exposure=-4) 
    # temperature
    if comboSystem:
        temp_view = "temp_combo"
    else:
        temp_view = "temp"

    # read temp
    if microwave_system:
        self.compare_text(
        text_name = f"Running menu {system_program} power",
        im_read= self.crop_image(img, ["running", "microwave"]),
        documentation_read= read_set_temp,
        compare_number = True,
        )
        ### read frequency
        try:
            read_power = int(image_to_text(self.crop_image(img, ["running", "microwave"])))
        except ValueError:
            read_power = '10'
        try:
            freq = next(
                (hz for hz, powers in power_map.items() if read_power in powers),
                None
            )
        except Exception as ex:
            print('can not be converted power',ex)
            freq = 3000
        
        
        measured_f = read_frequency(self)
        tolerance = 50
        if freq is None:
            self.true_icon(
            text_name=f"Reading frequency failed (power {read_power} not in power map)",
            icon_read=False,
            )
            return
        if measured_f is None:
            self.true_icon(
            text_name="Reading frequency failed (invalid value from DAS)",
            icon_read=False,
            )
            return
        if abs(measured_f - freq) <= tolerance:
            self.true_icon(
            text_name=f"Reading frequency {freq} == {measured_f} Hz",
            icon_read=True,
            )
        else:
            self.true_icon(
            text_name=f"Reading frequency {freq} != {measured_f} Hz",
            icon_read=False,
            )

    else:
        self.compare_text(
            text_name=f"Running menu {system_program} temperature",
            im_read=self.crop_image(img, ["running", temp_view]),
            documentation_read=read_set_temp,
            compare_number=True,
        )
    # read time count down 1 min
    try:
        if microwave_system:
            read_time_down = convert_running_time(self,system_program,read_set_time,microwave_system)
            
        else:
            read_time_down = convert_running_time(self,system_program,read_set_time,microwave_system)
    except Exception as ex:
        print( 'can not be converted time',ex)
        read_time_down = read_set_time
        
    self.compare_text(
        text_name = f"Running menu {system_program} time hour",
        im_read= self.crop_image(img, [f"running", "time_h"]),
        documentation_read= read_time_down[0:2], # get only hour
        compare_number = True,
        )
        # temperature
    self.compare_text(
        text_name = f"Running menu {system_program} time minutes",
        im_read= self.crop_image(img, [f"running", "time_min"]),
        documentation_read= read_time_down[3:5], # get only min
        compare_number = True,
        )
    # moisture / power (samo pri combo)
    if comboSystem:
        if "+Microwave" in system_program:
            combo_view = "microwave_combo"
            temp_name = "power"
        else:
            combo_view = "moist"
            temp_name = "moisture"

        self.compare_text(
            text_name=f"Running menu {system_program} {temp_name}",
            im_read=self.crop_image(img, ["running", combo_view]),
            documentation_read=read_set_moisture,
            compare_number=True,
        )
        
    if 'Steam' in system_program:
        sleep(60)  # wait to steam heater on
    
    self.check_all_heaters(system_program, system_heaters,system_program)  # check preheat heaters
    self.raise_temperature_to_setpoint(20)
    self.tester.device.touch[30].push() # stop
    sleep(1)
    self.tester.device.touch[90].push() # stop program
    sleep(3)
    self.tester.device.touch[92].push()  # remove steam cancel
    sleep(2)
    self.tester.device.touch[92].push()  # remove steam cancel
    sleep(2)
    self.tester.device.touch[29].push() # home
    self.tester.das.set_pwm2 = (0, 50) # oven fan speed
    self.steam_reduction()
    self.tester.das.digital_out[self.switch('DOOR')] = 0
    #sleep(30)
    sleep(5)
    self.set_temp_PT1000(15) # set temp to 20
    self.tester.das.digital_out[self.switch('DOOR')] = 1
    
def set_parameters_prerunning(self,system_program,comboSystem):
    if self.tester.doc.system_parameters()[system_program]['SETTINGS']['DURATION']['CANBEUNLIMITED'] =='YES':
        time_middle = 59 if comboSystem else 46
        self.tester.device.touch[time_middle].push()  # push time middle
        sleep(2)
    # set random temp and time moisture
    # Slide temperature/power
    slide_temp = 8 if comboSystem else 5
    microwave_system = system_program in ['Microwave', 'MicrowaveDefrost']
    read_set_moisture = None
    if microwave_system:
        self.set_time_manual(f"{randint(62,90)}:00",combo_system=comboSystem)
        self.tester.device.touch[slide_temp].slide(repeat=randint(0,1), scroll_rotate=randint(0,1), scroll_direction=True, slide_speed='normal')
        sleep(2)
        img = self.grab_image(set_exposure=-6)

        # read all set parameters
        viewDisplay = 'program_combo' if comboSystem else 'program_normal'
        try:
            read_set_temp = re.findall(r'\d+', image_to_text(self.crop_image(img, ["program_normal", "temp"])))[0]
        except IndexError:
            read_set_temp = image_to_text(self.crop_image(img, ["program_normal", "temp"]))
        read_set_time = image_to_text(self.crop_image(img, ["program_normal", "time"]))
        # convert to H:M
        read_set_time =  f"{read_set_time[3:5]}:{read_set_time[0:2]}"
    else:
        if system_program in ['LargeGrill']:
            ... # skip slide for large grill because of heater working
        else:
            self.tester.device.touch[slide_temp].slide(repeat=randint(1,5), scroll_rotate=randint(0,1), scroll_direction=True, slide_speed='normal')

        # Slide moisture/power if combo
        if comboSystem:
            self.tester.device.touch[9].slide(repeat=randint(0,2), scroll_rotate=randint(0,1), scroll_direction=True, slide_speed='normal')

        self.set_time_manual(f"01:{randint(11,58)}",combo_system=comboSystem)
        sleep(2)
        img = self.grab_image(set_exposure=-5)
        # read all set parameters
        viewDisplay = 'program_combo' if comboSystem else 'program_normal'
        try:
            read_set_temp = re.findall(r'\d+', image_to_text(self.crop_image(img, [f"{viewDisplay}", "temp"])))[0]
        except IndexError:
            read_set_temp = image_to_text(self.crop_image(img, [f"{viewDisplay}", "temp"]))
        read_set_time = image_to_text(self.crop_image(img, [f"{viewDisplay}", "time_min"]))
        if comboSystem:
            try:
                read_set_moisture = re.findall(r'\d+', image_to_text(self.crop_image(img, [f"program_combo", "moist_power"])))[0]
            except IndexError:
                read_set_moisture = image_to_text(self.crop_image(img, [f"program_combo", "moist_power"])) if comboSystem else None
        
    return read_set_temp,read_set_time,read_set_moisture,viewDisplay

def set_temp_time_and_check_heaters(self,program,comboSystem,find_program):
    self.set_language_manual('en')
    self.tester.das.set_pwm1 = (20, 50)
    
    for index, system_program in enumerate(self.tester.doc.system_programs(program)):
        #if index == 5:
        #   break
        self.standby_mode(steam_reduct=True)
        self.find_menu(find_program)
        touch_system_down = 51 if comboSystem else 40
        self.tester.device.touch[touch_system_down].push(index)  # system down
        self.text_name(f"Prerunning set randum temp,time and moisture {system_program}", report_create=10)
        read_set_temp,read_set_time,read_set_moisture, viewDisplay= set_parameters_prerunning(self,system_program,comboSystem)
        
        print(40*'###')
        print('reading prerunning','#',system_program,'#',read_set_temp,'#',read_set_time,'#')
        self.tester.device.button[1].push()
        sleep(3)
        #self.tester.device.touch[92].push()  # must be deleted steam cancel
        self.tester.das.set_pwm2 = (350, 50) # oven fan speed
        self.steam_open_door()
        sleep(2)
        check_parameters_heaters_running(self,system_program,comboSystem,read_set_temp,read_set_time,read_set_moisture)

def set_temp_time_and_check_heaters_extra(self,programCombo,program,find_program=None,buttonStart= 86):
    self.set_language_manual('en')
    system_heaters = self.digital_box_heaters()
    self.tester.das.set_pwm1 = (100, 50)
    for index, system_program in enumerate(self.tester.doc.system_programs(program)):
        self.standby_mode(steam_reduct=True)
        self.find_menu(find_program)
        comboSystem = system_program in programCombo
        viewDisplay = 'program_combo' if comboSystem else 'program_normal'
        self.tester.device.touch[buttonStart+index].push()  # go to program
        sleep(3)
        read_set_temp,read_set_time,read_set_moisture, viewDisplay= set_parameters_prerunning(self,system_program,comboSystem)
        ## test
        print(40*'###')
        print('reading prerunning',system_program,read_set_temp,read_set_time)
        """
        img = self.grab_image(set_exposure=-5)
        
        self.compare_text(
            text_name = f"preraninng {system_program} temperature",
            im_read= self.crop_image(img, [f"{viewDisplay}", "temp"]),
            documentation_read= read_set_temp,
            compare_number = True,
            )
        self.compare_text(
            text_name = f"preraninng {system_program} time",
            im_read= self.crop_image(img, [f"{viewDisplay}", "time_min"]),
            documentation_read= read_set_time,
            compare_number = True,
            )
        self.compare_text(
            text_name = f"preraninng {system_program} all",
            im_read= self.crop_image(img, [f"display", "all"]),
            documentation_read= 'test',
            compare_number = True,
            )
        """
        self.tester.device.button[1].push()
        self.steam_open_door()
        self.tester.das.set_pwm2 = (350, 50) # oven fan speed
        check_parameters_heaters_running(self,system_program,comboSystem,read_set_temp,read_set_time,read_set_moisture)
class AutoTest:
    model: str

    def Steam_running(self):
        if 'SS' in self.tester.doc.model.name:
            menu_name = 'HOME_STEAM'
            set_temp_time_and_check_heaters(self,comboSystem=True,program='Steam',find_program=menu_name)
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have steam program", report_create=20)
    
    def Combi_steam_running(self):
        if 'MF_SS' in self.tester.doc.model.name:
            menu_name = 'HOME_COMBI1'
            set_temp_time_and_check_heaters(self,comboSystem=True,program='Combi Steam',find_program=menu_name)
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have combi steam program", report_create=20)
    
    def Oven_running(self):
        if 'MF' in self.tester.doc.model.name:
            menu_name = 'HOME_OVEN'
            set_temp_time_and_check_heaters(self,comboSystem=False,program='Oven',find_program=menu_name)
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have oven program", report_create=20)    
    
    def Combi_microwave_running(self):
        if 'MF' in self.tester.doc.model.name and 'MW' in self.tester.doc.model.name:
            menu_name = 'HOME_COMBI2'
            set_temp_time_and_check_heaters(self,comboSystem=True,program='Combi Microwave',find_program=menu_name)
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have combi microwave program", report_create=20)    
    
    def Microwave_running(self):
        if 'MW' in self.tester.doc.model.name:
            menu_name = 'HOME_MICROWAVE'
            set_temp_time_and_check_heaters(self,comboSystem=False,program='Microwave',find_program=menu_name)
            
        else:
            self.text_name(f"Model {self.tester.doc.model.name} not have microwave program", report_create=20)   
    
    def Non_food_running(self):
        program = 'Non-food'
        programCombo = ['Oshibori'] # must be list
        buttonStart = 85  # start with button in extra menu
        set_temp_time_and_check_heaters_extra(self,programCombo,program,'EXTRAS_NONFOOD',buttonStart)

    def Warming_running(self):
        program ="Warming"
        programCombo = ['HotAir+SteamReheat'] # must be list
        set_temp_time_and_check_heaters_extra(self,programCombo,program,'EXTRAS_WARMING')
    
    def Preserving_running(self):
        program ="Preserving"
        programCombo = [None] # must be list
        set_temp_time_and_check_heaters_extra(self,programCombo,program,'EXTRAS_PRESERVING')
        
    def Defrost_running(self):
        program ="Defrost"
        programCombo = ['SteamDefrost']
        set_temp_time_and_check_heaters_extra(self,programCombo,program,'EXTRAS_DEFROST')
    
    def Reheat_programs_running(self):
        self.standby_mode(steam_reduct=True)
        self.set_language_manual('en')  
        self.find_menu('EXTRAS_WARMING')
        #self.tester.device.touch[85].push()  # go to program reheat programs
        menu_auto_recipes(self,'en',menu_check='running',recipes_name='REHEAT')
    
    def Drying_programs_running(self):
        self.standby_mode(steam_reduct=True)
        self.set_language_manual('en')  
        self.find_menu('EXTRAS_PRESERVING')
        #self.tester.device.touch[85].push()  # go to program reheat programs
        menu_auto_recipes(self,'en',menu_check='running',recipes_name='DEHYDRATION')
    
    def Defrost_programs_running(self):
        self.standby_mode(steam_reduct=True)
        self.set_language_manual('en')  
        self.find_menu('EXTRAS_DEFROST')
        #self.tester.device.touch[85].push()  # go to program reheat programs
        menu_auto_recipes(self,'en',menu_check='running',recipes_name='DEFROST')
    
    def Auto_recipes_running(self):
        self.standby_mode(steam_reduct=True)
        self.set_language_manual('en')  
        self.find_menu('EXTRAS_AUTO')
        menu_auto_recipes(self,'en',menu_check='running')
        
    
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
