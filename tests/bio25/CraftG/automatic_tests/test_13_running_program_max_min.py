import os
import re
from random import randint
from time import sleep, time
from types import MethodType
from typing import Callable, cast
import tester
import xlrd
from tester.helpers.fileio import (
    file_by_tag_and_extension,
    sheet_by_tag,
    tabular_sheet_to_dict,
)
from tester._doc._bio25 import Bio25
from tester._device._bio25._device import _Bio25Base
from bio25.CraftG import dc,test_base_factory
from bio25 import DIGITAL_BOX_PATH
from bio25.data import DATA_ROOT, SELECT_EXECUTOR, TEMP_RANGE,MODEL_SKIPPED_G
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
OVEN_TYPE = dc.Type.CraftG
OVEN_BRAND = dc.Brand.DEFAULT
OVEN_MODEL = dc.ModelG.B_MF_SS_MW_60
doc = Bio25(OVEN_TYPE, OVEN_MODEL, OVEN_BRAND)
doc.configure(DATA_ROOT)
function = ["Extra_programs_min_max","Microwave_min_max","Combi_microwave_min_max","Oven_min_max",
            "Steam_min_max","Combi_steam_min_max"]

# Validate min/max temperature behavior for all programs in the selected category.
# Flow: enter the menu, select one system, set min/max target temperature, start the program,
# confirm pre-run text, close tank/door, wait for heater activation, verify the running screen,
# then exit and clean the steam system before moving to the next program.
def check_min_max_other_system(self,find_menu: str ,system_menu: str):
    system_heaters = self.digital_box_heaters()
    #self.device_off()
    preheat_off ='SETTINGS_COOKING_PREHEAT_NO-PREHEAT'
    self.find_menu(preheat_off)
    self.tester.device.encoder[0].push()
    self.standby_mode()
    self.set_language_manual('en')
    system_heaters = self.digital_box_heaters()
    self.find_menu(find_menu) 
    self.set_temp_PT1000(5) 
    for index, system_program in enumerate(self.tester.doc.system_programs(system_menu)):
        # Select a single system from the available list and run the same min/max validation flow.
        self.text_name(f'Check system {system_program}',report_create=30)
        self.tester.device.encoder[0].push()
        self.tester.device.encoder[0].push(1)
        self.tester.device.encoder[0].rotate(index)
        self.tester.device.encoder[0].push(1)

        temp = self.tester.doc.system_parameters()[system_program]['SETTINGS']['TEMPERATURE']
        heaters = self.tester.doc.system_parameters()[system_program]['HEATERS']
        if '-' in (str(temp['MIN']).replace('L','')) or '-' in (str(temp['MAX']).replace('L','')):
            # Programs without a temperature range use the proposed temperature and only verify the default run state.
            temp_default = temp['Proposed']
            img = self.grab_image(-4)
            system = self.normalize_mode(system_program)
            self.compare_text(f'Title pre-running {system}',self.crop_image(img,["pre_running_menu", "title"]),
                            self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language='en',threshold=0.7)
            self.tester.device.encoder[0].rotate(-2)
            self.tester.device.encoder[0].push(1)
            self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
            self.tester.das.digital_out[self.switch('DOOR')] = 1 # door close
            moisture = self.tester.doc.system_parameters()[system_program]['SETTINGS']['MOISTURE']["Proposed"]

            if str(moisture) not in '-':
                sleep(1)
                self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read
                sleep(3)
                self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read

            sleep(5)
            img = self.grab_image(-4)
            self.compare_text(f'Title running {system}',self.crop_image(img,["pre_running_menu", "title"]),
                            self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language='en',threshold=0.7)
            self.check_all_heaters(heaters, system_heaters, text=f'Check system heaters set proposed temperature')
            self.tester.device.button[1].push()
            self.tester.device.encoder[0].push()
            self.tester.device.button[1].push()

            if str(moisture) not in '-':
                #self.steam_reduction()
                self.steam_empty_tank()
            self.set_temp_PT1000(5)

        else:
            # Programs with a temperature range are tested twice: once at minimum and once at maximum.
            for index_repeat in range(2):
                temp_min = int(str(temp['MIN']).replace('L',''))
                temp_max = int(str(temp['MAX']).replace('L',''))
                temp_default = int(str(temp['Proposed']).replace('L',''))
                temp_step = int(str(temp["STEP"]).replace('-','1'))
                self.tester.device.encoder[0].rotate(1)
                self.tester.device.encoder[0].push(1)

                if index_repeat == 0:
                    # First pass sets the minimum allowed temperature and starts the program.
                    rotate_steps = -int((temp_default - temp_min) / int(temp_step)) - 3
                    self.tester.device.encoder[0].rotate(rotate_steps)
                    self.tester.device.encoder[0].push(1)
                else:
                    # Second pass sets the maximum allowed temperature and re-checks heater activation.
                    rotate_steps = int((temp_max - temp_default) / int(temp_step)) + 3
                    self.tester.device.encoder[0].rotate(rotate_steps)
                    self.tester.device.encoder[0].push(1)

                img = self.grab_image(-4)
                system = self.normalize_mode(system_program)
                self.compare_text(f'Title pre-running {system}',self.crop_image(img,["pre_running_menu", "title"]),
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language='en',threshold=0.7)
                self.tester.device.encoder[0].rotate(-3)
                self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
                self.tester.das.digital_out[self.switch('DOOR')] = 1 # door close
                self.tester.device.encoder[0].push(1)
                moisture = self.tester.doc.system_parameters()[system_program]['SETTINGS']['MOISTURE']["Proposed"]

                if str(moisture) not in '-':
                    sleep(1)
                    self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read
                    sleep(3)
                    self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read

                sleep(5)
                img = self.grab_image(-4)
                self.compare_text(f'Title running {system}',self.crop_image(img,["pre_running_menu", "title"]),
                                self.tester.doc.translation_table[f'SYSTEM_TITLE_{system}']['en'].upper(),language='en',threshold=0.7)
                if index_repeat == 0:
                    self.check_all_heaters('MIN_MAX', system_heaters, text=f'Check system heaters set min temperature {system}')
                else:
                    self.check_all_heaters(heaters, system_heaters, text=f'Check system heaters set max temperature {system}')
                self.tester.device.button[1].push()
                self.tester.device.encoder[0].push()
                self.tester.device.button[1].push()
                sleep(1)
                if str(moisture) not in '-':
                    #self.steam_reduction()
                    self.steam_empty_tank()
                self.set_temp_PT1000(5)
                if index_repeat == 0:
                    # Return to the current system for the second pass at the maximum setting.
                    self.tester.device.encoder[0].push(1)
                    sleep(1)
                    self.tester.device.encoder[0].push(1)
                    self.tester.device.encoder[0].rotate(index)
                    self.tester.device.encoder[0].push(1)
                sleep(1)
        self.set_temp_PT1000(5)
        if str(moisture) not in '-':
            #self.steam_reduction()
            self.steam_empty_tank()
    
    self.tester.device.button[1].push(2)


# Validate the min/max behavior of every extra program and cleanup action for each node.
# Flow: iterate through the Standby menu, skip unsupported nodes, select one program,
# configure min/max target temperature, start it, validate the pre-run and running screen,
# exit the program, reset the temperature, and return to Standby for the next item.
def check_min_max_extra_system(self):
    MENU ='Standby'
    system_heaters = self.digital_box_heaters()
    self.tester.das.set_pwm1 = (100, 50)
    for index, idle_menu in enumerate(self.tester.doc.menu_tree[MENU, 0].children):
        if idle_menu.name in [
            'HOME_AUTOPROGRAMS',
            "HOME_STAGECOOKING",
            "HOME_SAVED",
            "HOME_COMBI-MICRO",
            "HOME_MICROWAVE",
            "HOME_OVEN",
            "HOME_STEAM",
            "HOME_COMBI-STEAM",
        ]:
            continue
        self.text_name(f'Check system {idle_menu.name}',report_create=30)
        for index, node in enumerate(self.tester.doc.menu_tree[idle_menu.name, 0]):
            # Handle one node at a time so the same steps are repeated consistently for all extra programs.
            #'MW',#'MICROWAVE',
            if any(x in node.name for x in ['MW','MICROWAVE','PROGRAMS','PYROLYSIS','DESCALE']):
                continue

            system = self.normalize_mode(node.name)
            self.find_menu(node.name)
            self.tester.device.encoder[0].push(1)
            sleep(3)

            temp = self.tester.doc.system_parameters()[system]['SETTINGS']['TEMPERATURE']
            heaters = self.tester.doc.system_parameters()[system]['HEATERS']

            if '-' in (str(temp['MIN']).replace('L','')) or '-' in (str(temp['MAX']).replace('L','')):
                # Some programs have no adjustable target temperature, so they are checked at the proposed value only.
                temp_default = temp['Proposed']
                if node.name in['SYSTEM_TITLE_STEAM_CLEAN','SYSTEM_TITLE_AQUA_CLEAN']:
                    self.t.device.encoder[0].rotate(1)
                    self.t.device.encoder[0].push()
                    img = self.grab_image(-4)
                    self.compare_text(f'Title pre-running {node.name}',self.crop_image(img,["pre_running_menu", "title"]),
                    self.tester.doc.translation_table[f'{node.name}']['en'].upper(),language='en',threshold=0.7)
                    sleep(1)
                    self.t.device.encoder[0].rotate(1)
                    self.t.device.encoder[0].push()
                else:
                    img = self.grab_image(-4)
                    self.compare_text(f'Title pre-running {node.name}',self.crop_image(img,["pre_running_menu", "title"]),
                    self.tester.doc.translation_table[f'{node.name}']['en'].upper(),language='en',threshold=0.7)
                    self.tester.device.encoder[0].rotate(-2)
                    self.tester.device.encoder[0].push(1)
                self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
                self.tester.das.digital_out[self.switch('DOOR')] = 1 # door close
                moisture = self.tester.doc.system_parameters()[system]['SETTINGS']['MOISTURE']["Proposed"]
                if str(moisture) not in '-':
                    sleep(1)
                    self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read
                    sleep(3)
                    self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
                sleep(5)
                img = self.grab_image(-4)
                self.compare_text(f'Title pre-running {node.name}',self.crop_image(img,["pre_running_menu", "title"]),
                                self.tester.doc.translation_table[f'{node.name}']['en'].upper(),language='en',threshold=0.7)
                if system == 'KeepWarm':
                    heaters = 'C'
                self.check_all_heaters(heaters,system_heaters,text=f'Check system heaters {system}')
                if node.name in['SYSTEM_TITLE_STEAM_CLEAN','SYSTEM_TITLE_AQUA_CLEAN']:
                    self.tester.device.button[1].push()
                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].push()
                    self.tester.device.button[1].push()
                else:
                    self.tester.device.button[1].push()
                    self.tester.device.encoder[0].push()
                    self.tester.device.button[1].push()

                if str(moisture) not in '-':
                    #self.steam_reduction()
                    self.steam_empty_tank()
                self.set_temp_PT1000(5)

            else:
                # Adjustable programs are checked at both ends of the allowed range: minimum and maximum.
                for index_repeat in range(2):
                    temp_min = int(str(temp['MIN']).replace('L',''))
                    temp_max = int(str(temp['MAX']).replace('L',''))
                    temp_default = int(str(temp['Proposed']).replace('L',''))
                    temp_step = int(str(temp["STEP"]).replace('-','1'))

                    self.tester.device.encoder[0].rotate(1)
                    self.tester.device.encoder[0].push(1)

                    if index_repeat == 0:
                        # Minimum pass: move the temperature down to the allowed minimum before running.
                        rotate_steps = -int((temp_default - temp_min) / int(temp_step) - 3)
                        self.tester.device.encoder[0].rotate(rotate_steps)
                        self.tester.device.encoder[0].push(1)
                    else:
                        # Maximum pass: move the temperature up to the allowed maximum before running.
                        rotate_steps = int((temp_max - temp_default) / int(temp_step) + 3)
                        self.tester.device.encoder[0].rotate(rotate_steps)
                        self.tester.device.encoder[0].push(1)

                    img = self.grab_image(-4)
                    self.compare_text(f'Title pre-running {node.name}',self.crop_image(img,["pre_running_menu", "title"]),
                                    self.tester.doc.translation_table[f'{node.name}']['en'].upper(),language='en',threshold=0.7)
                    self.tester.device.encoder[0].rotate(-3)
                    self.tester.device.encoder[0].push(1)
                    self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read
                    self.tester.das.digital_out[self.switch('DOOR')] = 1 # door close
                    moisture = self.tester.doc.system_parameters()[system]['SETTINGS']['MOISTURE']["Proposed"]

                    if str(moisture) not in '-':
                        sleep(1)
                        self.tester.das.digital_out[self.switch('TANK')] = 0 # tank read
                        sleep(3)
                        self.tester.das.digital_out[self.switch('TANK')] = 1 # tank read

                    sleep(5)
                    img = self.grab_image(-4)
                    self.compare_text(f'Title running {node.name}',self.crop_image(img,["pre_running_menu", "title"]),
                                    self.tester.doc.translation_table[f'{node.name}']['en'].upper(),language='en',threshold=0.7)
                    if index_repeat == 0:
                        self.check_all_heaters('MIN_MAX', system_heaters, text=f'Check system heaters set temperature min {system}')
                    else:
                        if system == 'KeepWarm':
                            heaters = 'C'
                        self.check_all_heaters(heaters, system_heaters, text=f'Check system heaters set temperature max {system}')
                    self.tester.device.button[1].push()
                    self.tester.device.encoder[0].push()
                    self.tester.device.button[1].push()

                    if str(moisture) not in '-':
                        #self.steam_reduction()
                        self.steam_empty_tank()
                    self.set_temp_PT1000(5)

                    if index_repeat == 0:
                        # After the minimum check, restore the menu position and continue with the maximum pass.
                        self.tester.device.encoder[0].push(1)
                        self.tester.device.encoder[0].rotate(index)
                        self.tester.device.encoder[0].push(1)
                        sleep(3)

            self.standby_mode()
    self.standby_mode()
    
# Set the temperature to the selected min/max endpoint for the current program.
def set_temp_min_max(self, rotate):
    self.tester.device.encoder[0].push(rotate)

class RunningMaxMin:
    model: str

    # Run the extra-program validation: prepare the appliance, enter Standby, and test all extra programs.
    def Extra_programs_min_max(self):
        #self.device_off()
        preheat_off ='SETTINGS_COOKING_PREHEAT_NO-PREHEAT'
        self.find_menu(preheat_off)
        self.tester.device.encoder[0].push()
        self.standby_mode()
        self.set_language_manual('en')
        self.set_temp_PT1000(5)
        self.tester.das.set_pwm1 = (100, 50)
        check_min_max_extra_system(self)
        self.tester.das.set_pwm1 = (0, 50)
    def Microwave_min_max(self):
        #if not self.find_menu('HOME_COMBI-MICRO'):
        #    self.text_name(f'This model does not support Combi Microwave',report_create=30)
        #else:
        check_min_max_other_system(self, 'HOME_MICROWAVE', 'Microwave')
    # Validate combi-microwave programs by iterating all available systems in that category.
    def Combi_microwave_min_max(self):
        #if not self.find_menu('HOME_COMBI-MICRO'):
        #    self.text_name(f'This model does not support Combi Microwave',report_create=30)
        #else:
        check_min_max_other_system(self, 'HOME_COMBI-MICRO', 'Combi Microwave')

    # Validate oven programs by testing each system at its minimum and maximum temperature settings.
    def Oven_min_max(self):
        #if not self.find_menu('HOME_OVEN'):
        #   self.text_name(f'This model does not support Oven',report_create=30)
        #else:
        check_min_max_other_system(self, 'HOME_OVEN', 'Oven')

    # Validate steam programs by checking both default and range-based heater activation.
    def Steam_min_max(self):
        #if not self.find_menu('HOME_STEAM'):
        #    self.text_name(f'This model does not support Steam',report_create=30)
        #else:
        check_min_max_other_system(self, 'HOME_STEAM', 'Steam')

    # Validate combi-steam programs using the same min/max workflow as the other categories.
    def Combi_steam_min_max(self):
        #if not self.find_menu('HOME_COMBI-STEAM'):
            #self.text_name(f'This model does not support Combi Steam',report_create=30)
        #else:
        check_min_max_other_system(self, 'HOME_COMBI-STEAM', 'Combi Steam')


# Dynamically register one min/max test case per supported model and selected function.
def generate_language_tests(all_models, all_function, class_name):

    def method_generator(function_name: str) -> MethodType:
        def auto_test(obj: RunningMaxMin) -> None:
            if hasattr(obj, function_name):
                getattr(obj, function_name)()
            else:
                raise AttributeError(f"{obj.__class__.__name__} has no method '{function_name}'")
        return auto_test

    # Add methods like , auto_function_zh_TW, etc.
    # Now set up classes
    module = get_module(__name__)
    for index, model in enumerate(all_models):
        if  model in ['B_MW_45','DEFAULT']: #'B_MW_45'
            continue
        attributes = {
            "model": model,
            **get_parametrized_methods_array(
                method_generator, all_function, [[s.strip()] for s in all_function]
            ),
        }
        name_suffix = f"_{index}" if index >= 10 else ""
        test_case = create_test_case(
            f"M{eval(f'_Bio25Base.ModelG.{model}.value')}_{model}{name_suffix}",
            attributes,
            (
                class_name,
                test_base_factory(eval(f"dc.ModelG.{model}"), dc.Brand.DEFAULT),
            ),
        )
        register_module_class(test_case, module)

generate_language_tests([model.name for model in _Bio25Base.ModelG],
                        function, RunningMaxMin)
